# TorAutoInstaller

A specialized Python library for automating the installation, setup, and management of the Tor service on Windows systems. This library allows developers to easily integrate Tor functionalities (either as a proxy client or a hidden service server) into their applications by importing classes and interacting with them as objects.

## 📦 Installation and Requirements

For the library to function correctly, the following directories must be present in the main project folder alongside the library files:
1.  **`tor/`**: Contains the official Tor files (must include `tor.exe`).
2.  **`nssm/`**: Contains the NSSM tool (must include `nssm.exe`).

## 🚀 Usage

The library is used by importing the three main classes: `TorClient`, `TorServer`, and `TorRemover`.

### 1. `TorClient` Class
Used to create a Tor service that runs as a local **SOCKS5 Proxy**, allowing your application to route connections through the Tor network.

#### Import and Initialization:
```python
from TorAutoInstaller import TorClient

# Create an object requesting administrator privileges (default)
client = TorClient(require_admin=True)

# Or run it without requesting elevated privileges (may fail if the script doesn't already have them)
# client = TorClient(require_admin=False)

# Start the installation and running process
client.install()
```

**Arguments:**

| Argument    | Type | Default | Description                                                                                                |
| :---------- | :--- | :------ | :--------------------------------------------------------------------------------------------------------- |
| `require_admin` | bool | `True`  | Determines if administrator privileges (UAC) should be automatically requested at runtime to install the service. |

**What does this class do?**
*   Copies Tor and NSSM files to `C:\Tor_Service`.
*   Creates a Windows service named "Tor".
*   Opens a SOCKS5 port on `127.0.0.1:9050`.
*   Opens a Control Port on `9051`.

### 2. `TorServer` Class
Used to set up a Hidden Service (V3). It creates a `.onion` domain and routes visitors from the Tor network to a local port on your machine.

#### Import and Initialization:
```python
from TorAutoInstaller import TorServer

# Initialize the server
server = TorServer(require_admin=True)

# Start the installation and run the service
server.install()
```

**Arguments:**

| Argument    | Type | Default | Description                                                                                                     |
| :---------- | :--- | :------ | :-------------------------------------------------------------------------------------------------------------- |
| `require_admin` | bool | `True`  | To request administrator privileges, install the service, and modify the firewall if necessary.                 |

**What does this class do?**
*   Installs the service in `C:\Tor_Service`.
*   Configures `torrc` for a Hidden Service.
*   **Port Forwarding**: Routes traffic coming from the Onion link (Port 80) to the local port `46759`.
    *   **Note**: Your application must be running and listening on port `46759` to receive connections.
*   Prints your `.onion` link (Hostname) after successful startup.

### 3. `TorRemover` Class
Used to clean up the system, stop the service, and delete all Tor-related files and directories created by this library.

#### Import and Initialization:
```python
from TorAutoInstaller import TorRemover

# Initialize the remover (you can customize paths if they were manually changed in the source code)
remover = TorRemover(
    install_dir=r"C:\Tor_Service",
    service_name="Tor",
    require_admin=True
)

# Execute the removal process
remover.remove()
```

**Arguments:**

| Argument    | Type | Default       | Description                                        |
| :---------- | :--- | :------------ | :------------------------------------------------- |
| `install_dir` | str  | `C:\Tor_Service` | The path to the directory where the service was installed. |
| `service_name`| str  | `Tor`         | The name of the Windows service to stop and delete. |
| `require_admin` | bool | `True`        | To request privileges for stopping and deleting the service from the system registry. |

**What does this class do?**
*   Forcefully kills `tor.exe` and `nssm.exe` processes.
*   Stops the Windows service and deletes it from the registry.
*   Deletes the `C:\Tor_Service` installation directory entirely.

⚠️ **Important Notes**

*   **Administrator Privileges**: Managing Windows services requires elevated privileges. The library is designed to request these privileges automatically, but it's recommended to run the main script as an administrator to avoid repetitive prompt windows.
*   **Paths**: The library uses hardcoded paths, specifically `C:\Tor_Service`, to ensure NSSM functions correctly.