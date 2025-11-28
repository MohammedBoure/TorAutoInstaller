import os
import shutil
import subprocess
import time
import sys
import ctypes

class TorServer:
    def __init__(self, require_admin=True):
        self.require_admin = require_admin
        
        self.BASE_DIR = os.path.dirname(os.path.abspath(__file__))
        self.SRC_TOR = os.path.join(self.BASE_DIR, "tor")
        self.SRC_NSSM_FOLDER = os.path.join(self.BASE_DIR, "nssm")
        
        self.SERVICE_NAME = "Tor"
        self.INSTALL_DIR = r"C:\Tor_Service"
        self.LOCAL_APP_PORT = 46759
        
        self.DEST_TOR = os.path.join(self.INSTALL_DIR, "tor")
        self.DEST_NSSM = os.path.join(self.INSTALL_DIR, "nssm")
        self.TOR_EXE = os.path.join(self.DEST_TOR, "tor.exe")
        self.TORRC = os.path.join(self.INSTALL_DIR, "torrc")
        self.HIDDEN_SVC_DIR = os.path.join(self.INSTALL_DIR, "hidden_service")
        self.LOG_FILE = os.path.join(self.INSTALL_DIR, "tor.log")

    def check_admin(self):
        try:
            is_admin = ctypes.windll.shell32.IsUserAnAdmin() != 0
        except:
            is_admin = False

        if is_admin:
            try:
                os.chdir(self.BASE_DIR)
            except:
                pass # في حال فشل تغيير المسار، نكمل
            return True

        if self.require_admin:
            print("[!] Admin privileges required. Elevating...")
            script = os.path.abspath(sys.argv[0])
            executable = sys.executable
            params = f'/k ""{executable}" "{script}""'
            try:
                ctypes.windll.shell32.ShellExecuteW(None, "runas", "cmd.exe", params, None, 1)
            except Exception as e:
                print(f"Error: {e}")
            sys.exit(0)
        else:
            print("[-] Running without Admin privileges (per configuration)...")
            return False

    def run_cmd(self, cmd, description):
        try:
            # التعديل: إجبار عدم استخدام shell=True إذا كان الأمر قائمة
            use_shell = isinstance(cmd, str)
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, shell=use_shell)
            print(f"... {description} OK")
            return True
        except subprocess.CalledProcessError as e:
            err_msg = e.stderr.decode().strip() if e.stderr else str(e)
            print(f"Failed: {description} | {err_msg}")
            return False

    def cleanup(self):
        print("Cleaning up old installation...")
        # استخدام shell=False عبر تمرير الأوامر كقوائم لتجنب خطأ WinError 3
        subprocess.run(["taskkill", "/F", "/IM", "tor.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["taskkill", "/F", "/IM", "nssm.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
        # التحقق من وجود الخدمة
        check = subprocess.run(["sc", "query", self.SERVICE_NAME], capture_output=True, text=True)
        if "1060" not in check.stdout:
            # إيقاف وحذف الخدمة بدون shell=True
            subprocess.run(["net", "stop", self.SERVICE_NAME], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["sc", "delete", self.SERVICE_NAME], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(2)
        
        if os.path.exists(self.INSTALL_DIR):
            try: shutil.rmtree(self.INSTALL_DIR, ignore_errors=True)
            except: pass

    def install(self):
        self.check_admin()
        
        if not os.path.exists(self.SRC_TOR) or not os.path.exists(self.SRC_NSSM_FOLDER):
            print(f"[ERROR] 'tor' or 'nssm' folders not found in: {self.BASE_DIR}")
            input("Press Enter to exit...")
            return

        self.cleanup()
        
        print("\nInstalling Tor Server (Hidden Service)...")
        try:
            os.makedirs(self.INSTALL_DIR, exist_ok=True)
            shutil.copytree(self.SRC_TOR, self.DEST_TOR, dirs_exist_ok=True)
            shutil.copytree(self.SRC_NSSM_FOLDER, self.DEST_NSSM, dirs_exist_ok=True)
        except Exception as e:
            print(f"File Error: {e}")
            if not self.require_admin:
                print("Hint: Try running with require_admin=True")
            return

        nssm_exe = None
        for root, dirs, files in os.walk(self.DEST_NSSM):
            if "nssm.exe" in files:
                nssm_exe = os.path.join(root, "nssm.exe")
                break
        
        if not nssm_exe:
            print("Error: nssm.exe not found!")
            return

        data_dir = os.path.join(self.INSTALL_DIR, "Data")
        config = f"""
DataDirectory {data_dir}
SocksPort 9050
HiddenServiceDir {self.HIDDEN_SVC_DIR}
HiddenServicePort 80 127.0.0.1:{self.LOCAL_APP_PORT}
HiddenServiceVersion 3
ControlPort 9051
CookieAuthentication 1
"""
        try:
            with open(self.TORRC, "w") as f:
                f.write(config.strip())
        except Exception as e:
            print(f"Config Error: {e}")
            return

        # جميع الأوامر هنا هي قوائم، لذا ستعمل بدون shell=True تلقائياً
        cmds = [
            ([nssm_exe, "install", self.SERVICE_NAME, self.TOR_EXE], "Creating Service"),
            ([nssm_exe, "set", self.SERVICE_NAME, "AppDirectory", self.DEST_TOR], "Setting WorkDir"),
            ([nssm_exe, "set", self.SERVICE_NAME, "AppParameters", f'-f "{self.TORRC}"'], "Setting Config"),
            ([nssm_exe, "set", self.SERVICE_NAME, "AppStdout", self.LOG_FILE], "Setting Logs"),
            ([nssm_exe, "set", self.SERVICE_NAME, "AppStderr", self.LOG_FILE], "Setting Logs"),
        ]

        for cmd, desc in cmds:
            if not self.run_cmd(cmd, desc):
                if not self.require_admin:
                    print("[!] This step usually requires Admin privileges.")
                return

        print("Starting Service...")
        if self.run_cmd(["net", "start", self.SERVICE_NAME], "Start"):
            print("\nWaiting for Onion Address...", end="")
            onion_file = os.path.join(self.HIDDEN_SVC_DIR, "hostname")
            for _ in range(40):
                if os.path.exists(onion_file):
                    with open(onion_file, "r") as f:
                        print(f"\n\n[SUCCESS] YOUR ONION: {f.read().strip()}")
                    break
                time.sleep(1)
                print(".", end="", flush=True)
        
        input("\nDone. Press Enter to close...")

if __name__ == "__main__":
    TorServer(require_admin=False).install()