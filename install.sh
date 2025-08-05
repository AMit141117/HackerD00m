
---

### 2. `install.sh`

```bash
#!/bin/bash

echo "[*] Updating package lists..."
sudo apt update

echo "[*] Installing Python3 and pip..."
sudo apt install -y python3 python3-pip

echo "[*] Installing required Python packages..."
pip3 install pillow

echo "[*] Installation complete. Run the tool with ./run.sh"
