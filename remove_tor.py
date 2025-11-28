import os
import shutil
import subprocess
import sys
import ctypes
import time

class TorRemover:
    def __init__(self, install_dir=r"C:\Tor_Service", service_name="Tor", require_admin=True):
        self.install_dir = install_dir
        self.service_name = service_name
        self.require_admin = require_admin

    def check_admin(self):
        try:
            is_admin = ctypes.windll.shell32.IsUserAnAdmin() != 0
        except:
            is_admin = False

        if is_admin:
            return True

        if self.require_admin:
            ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, " ".join(sys.argv), None, 1)
            sys.exit(0)
        else:
            print("[-] Running without Admin privileges...")
            return False

    def remove(self):
        self.check_admin()
        
        print("Removing Tor service and files...")
        os.system("taskkill /F /IM tor.exe >nul 2>&1")
        os.system("taskkill /F /IM nssm.exe >nul 2>&1")

        # Robust service deletion
        res = subprocess.run(["sc", "query", self.service_name], capture_output=True, text=True)
        if "1060" not in res.stdout:
            print("... Stopping service")
            subprocess.run(["net", "stop", self.service_name], stderr=subprocess.DEVNULL)
            time.sleep(2)
            print("... Deleting service")
            subprocess.run(["sc", "delete", self.service_name], stderr=subprocess.DEVNULL)

        # File deletion loop
        if os.path.exists(self.install_dir):
            print("... Removing files")
            for i in range(5):
                try:
                    shutil.rmtree(self.install_dir, ignore_errors=True)
                    if not os.path.exists(self.install_dir):
                        break
                except:
                    time.sleep(1)

        print("\nTor removal complete.")
        input("\nPress Enter to exit...")


if __name__ == "__main__":
    remover = TorRemover(require_admin=True)
    remover.remove()