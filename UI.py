import os
import subprocess
import threading
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext


class SSHKeyInstallerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Windows SSH Key Installer")
        self.root.geometry("760x560")
        self.root.minsize(700, 500)

        self.user_profile = os.environ.get("USERPROFILE", "")
        self.ssh_dir = os.path.join(self.user_profile, ".ssh")
        self.private_key = os.path.join(self.ssh_dir, "id_ed25519")
        self.public_key = os.path.join(self.ssh_dir, "id_ed25519.pub")

        self.build_ui()
        self.update_key_status()

    def build_ui(self):
        main = ttk.Frame(self.root, padding=12)
        main.pack(fill="both", expand=True)

        title = ttk.Label(main, text="SSH Passwordless Login Installer", font=("Segoe UI", 14, "bold"))
        title.pack(anchor="w", pady=(0, 10))

        form = ttk.LabelFrame(main, text="Connection Settings", padding=10)
        form.pack(fill="x", pady=(0, 10))

        ttk.Label(form, text="Ubuntu IP / Hostname:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.host_var = tk.StringVar(value="217.3.4.1")
        ttk.Entry(form, textvariable=self.host_var, width=35).grid(row=0, column=1, sticky="ew", padx=5, pady=5)

        ttk.Label(form, text="Username:").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.user_var = tk.StringVar(value="localuser")
        ttk.Entry(form, textvariable=self.user_var, width=35).grid(row=1, column=1, sticky="ew", padx=5, pady=5)

        ttk.Label(form, text="Port:").grid(row=2, column=0, sticky="w", padx=5, pady=5)
        self.port_var = tk.StringVar(value="22")
        ttk.Entry(form, textvariable=self.port_var, width=10).grid(row=2, column=1, sticky="w", padx=5, pady=5)

        form.columnconfigure(1, weight=1)

        status_frame = ttk.LabelFrame(main, text="SSH Key Status", padding=10)
        status_frame.pack(fill="x", pady=(0, 10))

        self.key_status_var = tk.StringVar(value="Checking...")
        ttk.Label(status_frame, textvariable=self.key_status_var).pack(anchor="w")

        ttk.Label(status_frame, text=f"Public key path: {self.public_key}").pack(anchor="w", pady=(6, 0))

        buttons = ttk.Frame(main)
        buttons.pack(fill="x", pady=(0, 10))

        ttk.Button(buttons, text="1. Check Key", command=self.update_key_status).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="2. Generate Key", command=self.generate_key_thread).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="3. Install Key to Linux", command=self.install_key_thread).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="4. Test SSH Login", command=self.test_ssh_thread).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Clear Log", command=self.clear_log).pack(side="right")

        log_frame = ttk.LabelFrame(main, text="Log Output", padding=10)
        log_frame.pack(fill="both", expand=True)

        self.log = scrolledtext.ScrolledText(log_frame, wrap="word", font=("Consolas", 10))
        self.log.pack(fill="both", expand=True)

        bottom = ttk.Frame(main)
        bottom.pack(fill="x", pady=(10, 0))

        ttk.Label(
            bottom,
            text="Σημείωση: Στο πρώτο install θα ζητηθεί password του Linux user μία τελευταία φορά."
        ).pack(anchor="w")

    def write_log(self, text):
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.root.update_idletasks()

    def clear_log(self):
        self.log.delete("1.0", "end")

    def update_key_status(self):
        pub_exists = os.path.exists(self.public_key)
        priv_exists = os.path.exists(self.private_key)

        if pub_exists and priv_exists:
            self.key_status_var.set("OK - Βρέθηκε SSH key pair (id_ed25519 / id_ed25519.pub)")
        elif pub_exists or priv_exists:
            self.key_status_var.set("WARNING - Βρέθηκε μόνο μέρος του key pair")
        else:
            self.key_status_var.set("NOT FOUND - Δεν υπάρχει SSH key pair")

    def run_command_live(self, command, shell=False):
        self.write_log(f"> Running: {command if isinstance(command, str) else ' '.join(command)}")
        try:
            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                stdin=subprocess.PIPE,
                text=True,
                shell=shell
            )

            while True:
                line = process.stdout.readline()
                if not line and process.poll() is not None:
                    break
                if line:
                    self.write_log(line.rstrip())

            return_code = process.wait()
            self.write_log(f"> Exit code: {return_code}")
            return return_code
        except Exception as e:
            self.write_log(f"ERROR: {e}")
            return -1

    def generate_key_thread(self):
        threading.Thread(target=self.generate_key, daemon=True).start()

    def install_key_thread(self):
        threading.Thread(target=self.install_key, daemon=True).start()

    def test_ssh_thread(self):
        threading.Thread(target=self.test_ssh, daemon=True).start()

    def generate_key(self):
        self.write_log("=== Generate SSH Key ===")
        os.makedirs(self.ssh_dir, exist_ok=True)

        if os.path.exists(self.private_key) or os.path.exists(self.public_key):
            overwrite = messagebox.askyesno(
                "Key already exists",
                "Υπάρχει ήδη id_ed25519 key.\nΘες overwrite;"
            )
            if not overwrite:
                self.write_log("Η δημιουργία key ακυρώθηκε από τον χρήστη.")
                return

        cmd = [
            "ssh-keygen",
            "-t", "ed25519",
            "-f", self.private_key,
            "-N", ""
        ]

        rc = self.run_command_live(cmd)
        self.update_key_status()

        if rc == 0:
            messagebox.showinfo("Success", "Το SSH key δημιουργήθηκε επιτυχώς.")
        else:
            messagebox.showerror("Error", "Αποτυχία δημιουργίας SSH key.")

    def install_key(self):
        self.write_log("=== Install Public Key to Linux ===")

        host = self.host_var.get().strip()
        user = self.user_var.get().strip()
        port = self.port_var.get().strip()

        if not host or not user or not port:
            messagebox.showerror("Error", "Συμπλήρωσε host, username και port.")
            return

        if not os.path.exists(self.public_key):
            messagebox.showerror("Error", "Δεν βρέθηκε public key. Πάτα πρώτα Generate Key.")
            return

        try:
            with open(self.public_key, "r", encoding="utf-8") as f:
                pubkey = f.read().strip()
        except Exception as e:
            messagebox.showerror("Error", f"Δεν μπόρεσα να διαβάσω το public key:\n{e}")
            return

        if not pubkey:
            messagebox.showerror("Error", "Το public key είναι κενό.")
            return

        remote_cmd = 'mkdir -p ~/.ssh && chmod 700 ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys'
        ssh_cmd = [
            "ssh",
            "-p", port,
            f"{user}@{host}",
            remote_cmd
        ]

        self.write_log("Θα ζητηθεί password του remote user μία τελευταία φορά.")
        self.write_log("Στέλνω το public key στο remote authorized_keys...")

        try:
            process = subprocess.Popen(
                ssh_cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True
            )

            # Στέλνουμε το public key στο stdin του ssh
            stdout_data, _ = process.communicate(pubkey + "\n")
            if stdout_data:
                for line in stdout_data.splitlines():
                    self.write_log(line)

            self.write_log(f"> Exit code: {process.returncode}")

            if process.returncode == 0:
                messagebox.showinfo("Success", "Το public key εγκαταστάθηκε επιτυχώς στο Linux.")
            else:
                messagebox.showerror("Error", "Αποτυχία εγκατάστασης key. Δες το log.")
        except Exception as e:
            self.write_log(f"ERROR: {e}")
            messagebox.showerror("Error", f"Αποτυχία:\n{e}")

    def test_ssh(self):
        self.write_log("=== Test Passwordless SSH Login ===")

        host = self.host_var.get().strip()
        user = self.user_var.get().strip()
        port = self.port_var.get().strip()

        if not host or not user or not port:
            messagebox.showerror("Error", "Συμπλήρωσε host, username και port.")
            return

        cmd = [
            "ssh",
            "-p", port,
            "-o", "BatchMode=yes",
            "-o", "StrictHostKeyChecking=accept-new",
            f"{user}@{host}",
            "echo SSH key login successful"
        ]

        rc = self.run_command_live(cmd)

        if rc == 0:
            messagebox.showinfo("Success", "Το passwordless SSH δουλεύει σωστά.")
        else:
            messagebox.showwarning(
                "Warning",
                "Το test απέτυχε.\n"
                "Αν είναι πρώτη φορά, έλεγξε permissions και το sshd_config στο Linux."
            )


if __name__ == "__main__":
    root = tk.Tk()
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:
        pass

    app = SSHKeyInstallerApp(root)
    root.mainloop()