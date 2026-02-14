#!/usr/bin/env python3
"""
PS4コントローラー操作情報をTCP/IP経由で送信するクライアント側プログラム
/dev/input/js0からジョイスティック情報を読み取り、サーバーに送信
"""

import socket
import struct
import threading
import time
import json
import sys
from dataclasses import dataclass
from typing import Optional

@dataclass
class ControllerState:
    """コントローラーの状態を表すデータクラス"""
    left_stick_x: float = 0.0
    left_stick_y: float = 0.0
    right_stick_x: float = 0.0
    right_stick_y: float = 0.0
    left_trigger: float = 0.0  # L2
    right_trigger: float = 0.0  # R2
    buttons: int = 0  # ビットマスクでボタン状態を保存
    dpad_x: float = 0.0
    dpad_y: float = 0.0

class PS4ControllerClient:
    def __init__(self, joystick_device="/dev/input/js0", server_host="localhost", server_port=8888):
        self.joystick_device = joystick_device
        self.server_host = server_host
        self.server_port = server_port
        self.controller_state = ControllerState()
        self.socket = None
        self.running = False
        self.connected = False
        
        # PS4コントローラーのボタンマッピング
        self.button_map = {
            0: 'X',      # Cross
            1: 'O',      # Circle  
            2: 'S',      # Square
            3: 'T',      # Triangle
            4: 'L1',     # L1
            5: 'R1',     # R1
            6: 'L2',     # L2 (digital)
            7: 'R2',     # R2 (digital)
            8: 'SHARE',
            9: 'OPTIONS',
            10: 'L3',    # Left stick click
            11: 'R3',    # Right stick click
            12: 'PS',    # PS button
            13: 'TOUCH'  # Touchpad click
        }
        
        # アナログスティックとトリガーのマッピング
        self.axis_map = {
            0: 'left_stick_x',
            1: 'left_stick_y', 
            2: 'left_trigger',   # L2 analog
            3: 'right_stick_x',
            4: 'right_stick_y',
            5: 'right_trigger',  # R2 analog
            6: 'dpad_x',         # D-pad horizontal
            7: 'dpad_y'          # D-pad vertical
        }

    def connect_to_server(self) -> bool:
        """サーバーに接続"""
        max_retries = 5
        retry_count = 0
        
        while retry_count < max_retries and self.running:
            try:
                self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.socket.connect((self.server_host, self.server_port))
                self.connected = True
                print(f"✅ サーバー {self.server_host}:{self.server_port} に接続しました")
                return True
            except Exception as e:
                retry_count += 1
                print(f"❌ サーバー接続エラー (試行 {retry_count}/{max_retries}): {e}")
                if retry_count < max_retries:
                    print(f"   {3}秒後に再試行...")
                    time.sleep(3)
                if self.socket:
                    try:
                        self.socket.close()
                    except:
                        pass
                    self.socket = None
        
        return False

    def send_controller_state(self):
        """コントローラー状態をサーバーに送信"""
        if not self.connected or not self.socket:
            return False
            
        try:
            # 状態をJSONに変換
            state_data = {
                'left_stick_x': self.controller_state.left_stick_x,
                'left_stick_y': self.controller_state.left_stick_y,
                'right_stick_x': self.controller_state.right_stick_x,
                'right_stick_y': self.controller_state.right_stick_y,
                'left_trigger': self.controller_state.left_trigger,
                'right_trigger': self.controller_state.right_trigger,
                'buttons': self.controller_state.buttons,
                'dpad_x': self.controller_state.dpad_x,
                'dpad_y': self.controller_state.dpad_y,
                'timestamp': time.time()
            }
            
            message = json.dumps(state_data).encode('utf-8')
            message_length = len(message)
            
            # メッセージ長とメッセージを送信
            self.socket.sendall(struct.pack('!I', message_length))
            self.socket.sendall(message)
            return True
            
        except (ConnectionResetError, BrokenPipeError):
            print("❌ サーバーとの接続が切断されました")
            self.connected = False
            return False
        except Exception as e:
            print(f"❌ 送信エラー: {e}")
            self.connected = False
            return False

    def read_joystick_events(self):
        """ジョイスティックイベントを読み取る"""
        last_send_time = 0
        send_interval = 0.016  # 約60FPS（16ms間隔）で送信制限
        
        try:
            with open(self.joystick_device, 'rb') as js_dev:
                print(f"🎮 ジョイスティック {self.joystick_device} を監視中...")
                while self.running:
                    # ジョイスティックイベントの構造: time(4), value(2), type(1), number(1)
                    event = js_dev.read(8)
                    if not event:
                        break
                    
                    time_stamp, value, event_type, number = struct.unpack('IhBB', event)
                    
                    # 初期化イベントをスキップ
                    if event_type & 0x80:
                        continue
                    
                    state_changed = False
                    
                    # ボタンイベント (type & 0x01)
                    if event_type & 0x01:
                        if number in self.button_map:
                            if value:  # ボタン押下
                                self.controller_state.buttons |= (1 << number)
                            else:      # ボタン離す
                                self.controller_state.buttons &= ~(1 << number)
                            
                            button_name = self.button_map[number]
                            action = '🔽' if value else '🔼'
                            print(f"   {action} ボタン {button_name}")
                            state_changed = True
                    
                    # アナログ軸イベント (type & 0x02)
                    elif event_type & 0x02:
                        if number in self.axis_map:
                            # 値を-1.0から1.0の範囲に正規化
                            normalized_value = value / 32767.0
                            axis_name = self.axis_map[number]
                            
                            # 微小な変化を無視（ノイズ除去）
                            old_value = getattr(self.controller_state, axis_name)
                            if abs(normalized_value - old_value) > 0.01:
                                setattr(self.controller_state, axis_name, normalized_value)
                                print(f"   📊 軸 {axis_name}: {normalized_value:.3f}")
                                state_changed = True
                    
                    # 送信頻度制限と状態送信
                    current_time = time.time()
                    if state_changed or (current_time - last_send_time) > 0.1:  # 100ms毎に定期送信
                        if current_time - last_send_time >= send_interval:
                            if self.connected:
                                if not self.send_controller_state():
                                    # 送信失敗時は再接続を試行
                                    print("🔄 サーバーへの再接続を試行中...")
                                    if self.connect_to_server():
                                        self.send_controller_state()
                            last_send_time = current_time
                        
        except FileNotFoundError:
            print(f"❌ エラー: ジョイスティックデバイス {self.joystick_device} が見つかりません")
            print("   PS4コントローラーが接続されているか確認してください")
            print("   デバイス一覧: ls /dev/input/js*")
        except PermissionError:
            print(f"❌ エラー: {self.joystick_device} へのアクセス権限がありません")
            print("   解決方法:")
            print(f"   sudo chmod 666 {self.joystick_device}")
            print("   または")
            print("   sudo usermod -a -G input $USER  # 再ログインが必要")
        except Exception as e:
            print(f"❌ ジョイスティック読み取りエラー: {e}")

    def monitor_connection(self):
        """接続状態を監視し、必要に応じて再接続"""
        while self.running:
            if not self.connected:
                print("🔄 サーバーへの接続を試行中...")
                self.connect_to_server()
            
            time.sleep(5)  # 5秒間隔で監視

    def show_status(self):
        """ステータス表示スレッド"""
        last_display = 0
        while self.running:
            current_time = time.time()
            if current_time - last_display > 2:  # 2秒間隔で表示
                status = "🟢 接続中" if self.connected else "🔴 切断中"
                print(f"📡 サーバー接続状況: {status} ({self.server_host}:{self.server_port})")
                last_display = current_time
            time.sleep(0.5)

    def start_client(self):
        """クライアントを開始"""
        self.running = True
        
        print("PS4コントローラー TCP/IP クライアント")
        print("=" * 50)
        print(f"🎮 ジョイスティックデバイス: {self.joystick_device}")
        print(f"🌐 サーバー: {self.server_host}:{self.server_port}")
        print()
        
        # 初回接続
        if not self.connect_to_server():
            print("❌ サーバーに接続できませんでした")
            return
        
        # 各種スレッドを開始
        joystick_thread = threading.Thread(target=self.read_joystick_events, daemon=True)
        connection_monitor_thread = threading.Thread(target=self.monitor_connection, daemon=True)
        status_thread = threading.Thread(target=self.show_status, daemon=True)
        
        joystick_thread.start()
        connection_monitor_thread.start()
        status_thread.start()
        
        try:
            print("🚀 コントローラー監視を開始しました (Ctrl+C で終了)")
            print("   PS4コントローラーを操作してください...")
            print()
            
            # メインスレッドは待機
            while self.running:
                time.sleep(1)
                
        except KeyboardInterrupt:
            print("\n🛑 クライアントを停止中...")
        finally:
            self.running = False
            if self.socket:
                try:
                    self.socket.close()
                except:
                    pass
            print("✅ クライアントを停止しました")

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='PS4コントローラー TCP/IP クライアント')
    parser.add_argument('--device', default='/dev/input/js0',
                       help='ジョイスティックデバイス (デフォルト: /dev/input/js0)')
    parser.add_argument('--host', default='localhost', 
                       help='サーバーのホスト名またはIPアドレス (デフォルト: localhost)')
    parser.add_argument('--port', type=int, default=8888,
                       help='サーバーのポート番号 (デフォルト: 8888)')
    
    args = parser.parse_args()
    
    # デバイスの存在確認
    import os
    if not os.path.exists(args.device):
        print(f"❌ エラー: デバイス {args.device} が見つかりません")
        print("利用可能なジョイスティックデバイス:")
        js_devices = [f for f in os.listdir('/dev/input/') if f.startswith('js')]
        if js_devices:
            for device in js_devices:
                print(f"  /dev/input/{device}")
        else:
            print("  なし - PS4コントローラーが接続されているか確認してください")
        sys.exit(1)
    
    client = PS4ControllerClient(args.device, args.host, args.port)
    client.start_client()

if __name__ == "__main__":
    main()
