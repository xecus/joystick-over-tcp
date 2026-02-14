# PS4 Controller TCP/IP Communication System

A Python program that transmits and receives PS4 controller input data over TCP/IP. Features a client-server architecture that can monitor multiple controllers simultaneously.

## Overview

This system consists of two programs:

- **Client (`joystick_client.py`)**: Reads PS4 controller input and sends it to the server via TCP
- **Server (`joystick_server.py`)**: Receives input data from clients and displays it in real-time

## Features

### Client Features
- Monitors all PS4 controller inputs (buttons, analog sticks, triggers, D-pad)
- Real-time transmission over TCP/IP (~60 FPS)
- Automatic reconnection functionality
- Transmission rate limiting and noise reduction
- Multi-client support

### Server Features
- Simultaneous connections from multiple clients
- Real-time display (10 FPS updates)
- Network latency measurement
- Visual analog value display (progress bars)
- Connection status monitoring

## Requirements

- Python 3.6 or higher
- Linux environment (access to joystick devices `/dev/input/js*`)
- PS4 controller (USB or Bluetooth connection)

## Setup

### 1. Download Files
```bash
git clone <this repository URL>
cd joystick-over-tcp
```

### 2. Verify PS4 Controller Connection
```bash
# Check joystick devices
ls /dev/input/js*

# Set permissions (if needed)
sudo chmod 666 /dev/input/js0
# or
sudo usermod -a -G input $USER  # requires re-login
```

## Usage

### Start Server (Display Side)
```bash
python3 joystick_server.py
```

Options:
- `--port PORT`: Server port number (default: 8888)

### Start Client (Controller Side)
```bash
python3 joystick_client.py
```

Options:
- `--device DEVICE`: Joystick device (default: `/dev/input/js0`)
- `--host HOST`: Server hostname/IP address (default: localhost)
- `--port PORT`: Server port number (default: 8888)

### Usage Examples

#### Local Environment
```bash
# Terminal 1: Start server
python3 joystick_server.py

# Terminal 2: Start client
python3 joystick_client.py
```

#### Over Network
```bash
# Server side (IP address: 192.168.1.100)
python3 joystick_server.py --port 9999

# Client side
python3 joystick_client.py --host 192.168.1.100 --port 9999
```

#### Multiple Controllers
```bash
# Client 1 (js0)
python3 joystick_client.py --device /dev/input/js0

# Client 2 (js1)
python3 joystick_client.py --device /dev/input/js1
```

## Display Information

The server displays the following information in real-time:

### Connection Information
- Number of connected clients
- IP address and port of each client
- Network latency
- Last update time

### Controller Input
- **Analog Sticks**: Left/right stick X/Y axes (-1.0 to 1.0)
- **Analog Triggers**: L2/R2 trigger pressure (-1.0 to 1.0)
- **D-Pad**: Horizontal/vertical input (-1.0 to 1.0)
- **Buttons**: List of currently pressed buttons

### Button Mapping
- **X, O, □, △**: Main buttons
- **L1, R1**: Shoulder buttons
- **L2, R2**: Trigger buttons (digital)
- **L3, R3**: Stick clicks
- **SHARE, OPTIONS**: System buttons
- **PS**: PS button
- **TouchPad**: Touchpad click

## Troubleshooting

### Controller Not Recognized
```bash
# Check devices
ls /dev/input/js*

# Check permissions
ls -l /dev/input/js0

# Connection test
cat /dev/input/js0  # Should display binary data if working
```

### Permission Errors
```bash
# Temporary solution
sudo chmod 666 /dev/input/js0

# Permanent solution
sudo usermod -a -G input $USER
# Then logout/login or restart
```

### Network Connection Errors
- Check firewall settings
- Verify port availability: `netstat -an | grep 8888`
- Confirm hostname/IP address is correct

## Technical Specifications

### Protocol
- **Communication**: TCP/IP
- **Data Format**: JSON
- **Message Format**: 4-byte length field + JSON payload

### Data Structure
```json
{
  "left_stick_x": 0.0,
  "left_stick_y": 0.0,
  "right_stick_x": 0.0,
  "right_stick_y": 0.0,
  "left_trigger": 0.0,
  "right_trigger": 0.0,
  "buttons": 0,
  "dpad_x": 0.0,
  "dpad_y": 0.0,
  "timestamp": 1234567890.123
}
```

### Performance
- **Transmission Rate**: ~60 FPS (16ms intervals)
- **Display Updates**: 10 FPS (100ms intervals)
- **Noise Reduction**: Ignores changes < 0.01
- **Connection Monitoring**: 5-second intervals

## License

This project is licensed under the [MIT License](LICENSE).

```text
MIT License

Copyright (c) 2026 Hiroyuki Ootaguro

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Author

Hiroyuki Ootaguro

## Contributing

Pull requests and issues are welcome. Please report bugs or feature requests via GitHub's issue tracker.