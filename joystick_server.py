#!/usr/bin/env python3
"""
PS4コントローラー操作情報を受信・表示するサーバー側プログラム
クライアントから送信されたコントローラー情報を受信して表示
"""

import socket
import struct
import json
import time
import threading
from typing import Dict, Any, Optional

class PS4ControllerDisplayServer:
    def __init__(self, port=8888):
        self.port = port
        self.running = False
        self.clients = {}  # {client_id: {'socket': socket, 'address': address, 'last_state': state}}
        self.client_counter = 0
        
        # ボタン名のマッピング（ビット位置 → ボタン名）
        self.button_names = {
            0: 'X (Cross)',
            1: 'O (Circle)',
            2: '□ (Square)', 
            3: '△ (Triangle)',
            4: 'L1',
            5: 'R1',
            6: 'L2 (Digital)',
            7: 'R2 (Digital)',
            8: 'SHARE',
            9: 'OPTIONS',
            10: 'L3 (Left Stick)',
            11: 'R3 (Right Stick)',
            12: 'PS Button',
            13: 'TouchPad'
        }

    def format_analog_value(self, value: float, name: str) -> str:
        """アナログ値を見やすい形式にフォーマット"""
        bar_length = 20
        if 'trigger' in name.lower():
            # トリガーは0.0-1.0の範囲
            normalized = (value + 1.0) / 2.0  # -1.0~1.0 を 0.0~1.0 に変換
            bar_pos = int(normalized * bar_length)
            bar = '█' * bar_pos + '░' * (bar_length - bar_pos)
            return f"{value:+6.3f} |{bar}|"
        else:
            # スティックは-1.0~1.0の範囲
            bar_pos = int((value + 1.0) / 2.0 * bar_length)
            bar = '░' * bar_pos + '█' + '░' * (bar_length - bar_pos - 1)
            return f"{value:+6.3f} |{bar}|"

    def get_pressed_buttons(self, button_mask: int) -> list:
        """押されているボタンのリストを取得"""
        pressed = []
        for bit, name in self.button_names.items():
            if button_mask & (1 << bit):
                pressed.append(name)
        return pressed

    def display_controller_states(self):
        """全クライアントのコントローラー状態を表示"""
        last_display_time = 0
        display_buffer = ""
        
        while self.running:
            try:
                current_time = time.time()
                # 表示の更新頻度を制限（10FPS、ちらつき軽減）
                if current_time - last_display_time < 0.1:
                    time.sleep(0.01)
                    continue
                
                # バッファに画面内容を構築
                display_buffer = ""
                display_buffer += "=" * 80 + "\n"
                display_buffer += "         PS4 コントローラー 表示サーバー\n"
                display_buffer += "=" * 80 + "\n"
                display_buffer += f"📡 サーバーポート: {self.port}\n"
                display_buffer += f"🔗 接続中のクライアント数: {len(self.clients)}\n"
                display_buffer += "\n"
                
                if not self.clients:
                    display_buffer += "⏳ クライアントの接続を待機中...\n"
                    display_buffer += "   クライアントプログラムを起動してPS4コントローラーを接続してください\n"
                else:
                    # 各クライアントの状態を表示
                    for client_id, client_info in self.clients.items():
                        if 'last_state' not in client_info or 'last_update' not in client_info:
                            continue
                            
                        state = client_info['last_state']
                        address = client_info['address']
                        last_update = client_info['last_update']
                        
                        display_buffer += f"🎮 クライアント {client_id} ({address[0]}:{address[1]})\n"
                        display_buffer += "-" * 60 + "\n"
                        
                        # 遅延計算（サーバーでの最後の受信時刻から計算）
                        time_since_update = (current_time - last_update) * 1000  # ミリ秒
                        client_timestamp = state.get('timestamp', 0)
                        
                        if client_timestamp > 0:
                            # クライアント送信時刻からの遅延
                            network_latency = (last_update - client_timestamp) * 1000
                            display_buffer += f"⏱️  ネットワーク遅延: {network_latency:.1f}ms, "
                            display_buffer += f"最終更新: {time_since_update:.0f}ms前\n"
                        else:
                            display_buffer += f"⏱️  最終更新: {time_since_update:.0f}ms前\n"
                        
                        # アナログスティック
                        display_buffer += "🕹️  アナログスティック:\n"
                        display_buffer += f"   左スティック X: {self.format_analog_value(state['left_stick_x'], 'stick')}\n"
                        display_buffer += f"   左スティック Y: {self.format_analog_value(state['left_stick_y'], 'stick')}\n"
                        display_buffer += f"   右スティック X: {self.format_analog_value(state['right_stick_x'], 'stick')}\n"
                        display_buffer += f"   右スティック Y: {self.format_analog_value(state['right_stick_y'], 'stick')}\n"
                        
                        # トリガー
                        display_buffer += "🎯 アナログトリガー:\n"
                        display_buffer += f"   L2 トリガー: {self.format_analog_value(state['left_trigger'], 'trigger')}\n"
                        display_buffer += f"   R2 トリガー: {self.format_analog_value(state['right_trigger'], 'trigger')}\n"
                        
                        # D-pad
                        display_buffer += "➡️  十字キー:\n"
                        display_buffer += f"   横方向: {self.format_analog_value(state['dpad_x'], 'dpad')}\n"
                        display_buffer += f"   縦方向: {self.format_analog_value(state['dpad_y'], 'dpad')}\n"
                        
                        # ボタン
                        pressed_buttons = self.get_pressed_buttons(state['buttons'])
                        display_buffer += "🔘 ボタン状態:\n"
                        if pressed_buttons:
                            display_buffer += f"   押下中: {', '.join(pressed_buttons)}\n"
                        else:
                            display_buffer += "   押下中: なし\n"
                        
                        display_buffer += "\n"
                
                display_buffer += "Ctrl+C で終了"
                
                # 一度に画面を更新（ちらつき軽減）
                print('\033[2J\033[H' + display_buffer, end='', flush=True)
                last_display_time = current_time
                
            except Exception as e:
                print(f"表示エラー: {e}")
                time.sleep(1)

    def handle_client(self, client_socket, address):
        """クライアント接続を処理"""
        client_id = self.client_counter
        self.client_counter += 1
        
        self.clients[client_id] = {
            'socket': client_socket,
            'address': address,
            'last_state': {},
            'last_update': time.time()
        }
        
        print(f"クライアント {client_id} ({address}) が接続しました")
        
        try:
            while self.running:
                # メッセージ長を受信（4バイト）
                length_data = client_socket.recv(4)
                if not length_data:
                    break
                    
                message_length = struct.unpack('!I', length_data)[0]
                
                # メッセージサイズの妥当性チェック
                if message_length > 10000:  # 10KB以上は異常
                    print(f"異常なメッセージサイズ: {message_length} bytes")
                    break
                
                # メッセージ本体を受信
                message_data = b''
                while len(message_data) < message_length:
                    chunk = client_socket.recv(min(1024, message_length - len(message_data)))
                    if not chunk:
                        break
                    message_data += chunk
                
                if len(message_data) != message_length:
                    break
                
                # 受信時刻を記録
                receive_time = time.time()
                
                # JSONデコードして状態を更新
                try:
                    controller_state = json.loads(message_data.decode('utf-8'))
                    self.clients[client_id]['last_state'] = controller_state
                    self.clients[client_id]['last_update'] = receive_time
                except json.JSONDecodeError as e:
                    print(f"JSONデコードエラー (クライアント {client_id}): {e}")
                    continue
                    
        except Exception as e:
            print(f"クライアント {client_id} でエラー: {e}")
        finally:
            # クライアントを削除
            if client_id in self.clients:
                del self.clients[client_id]
            try:
                client_socket.close()
            except:
                pass
            print(f"クライアント {client_id} ({address}) が切断されました")

    def start_server(self):
        """TCPサーバーを開始"""
        self.running = True
        
        # 表示スレッドを開始
        display_thread = threading.Thread(target=self.display_controller_states, daemon=True)
        display_thread.start()
        
        # TCPサーバーを開始
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        try:
            server_socket.bind(('0.0.0.0', self.port))
            server_socket.listen(5)
            print(f"表示サーバーがポート {self.port} で起動しました")
            print("コントローラークライアントの接続を待機中...")
            
            while self.running:
                try:
                    client_socket, address = server_socket.accept()
                    client_thread = threading.Thread(
                        target=self.handle_client, 
                        args=(client_socket, address),
                        daemon=True
                    )
                    client_thread.start()
                except KeyboardInterrupt:
                    break
                except Exception as e:
                    print(f"接続受け入れエラー: {e}")
                    
        except Exception as e:
            print(f"サーバーエラー: {e}")
        finally:
            self.running = False
            server_socket.close()
            print("表示サーバーを停止しました")

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='PS4コントローラー表示サーバー')
    parser.add_argument('--port', type=int, default=8888,
                       help='サーバーのポート番号 (デフォルト: 8888)')
    
    args = parser.parse_args()
    
    print("PS4コントローラー表示サーバー")
    print("=" * 40)
    print("このプログラムはクライアントから送信される")
    print("PS4コントローラーの操作情報を受信・表示します。")
    print()
    print(f"ポート: {args.port}")
    print("複数のクライアントに対応しています。")
    print()
    
    server = PS4ControllerDisplayServer(args.port)
    
    try:
        server.start_server()
    except KeyboardInterrupt:
        print("\n表示サーバーを停止中...")
        server.running = False

if __name__ == "__main__":
    main()
