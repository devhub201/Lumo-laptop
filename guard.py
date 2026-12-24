"""Phase 6: server guard. TCP check, down ho to TUMHARI likhi fix_command, phir sach report."""
import socket
import threading

import system


def port_open(host, port, timeout=5):
    try:
        with socket.create_connection((host, int(port)), timeout=timeout):
            return True
    except OSError:
        return False


class Guard:
    FAILS_BEFORE_FIX = 2
    MAX_FIXES = 3

    def __init__(self, store, config, check=port_open, run=None):
        self.store, self.config, self.check = store, config, check
        self.run = run or (lambda cmd: system.run_command(cmd, store.projects, self.stop))
        self.stop = threading.Event()
        self.state, self.alerts = {}, []

    def alert(self, text):
        self.alerts.append(text)
        self.store.log(f"Guard: {text}", None)

    def take_alerts(self):
        out, self.alerts = self.alerts, []
        return out

    def status(self):
        return [{"name": s["name"], "up": self.state.get(s["name"], {}).get("up")}
                for s in self.config().get("servers", [])]

    def once(self):
        for server in self.config().get("servers", []):
            if self.stop.is_set():
                return
            name = server["name"]
            st = self.state.setdefault(name, {"up": None, "fails": 0, "fixes": 0})
            if self.check(server["host"], server["port"]):
                if st["up"] is False:
                    self.alert(f"{name} wapas online hai.")
                st.update(up=True, fails=0, fixes=0)
                continue
            st["fails"] += 1
            if st["fails"] < self.FAILS_BEFORE_FIX:  # ek miss pe restart nahi
                continue
            if st["up"] is not False:
                st["up"] = False
                self.alert(f"{name} offline hai.")
            fix = server.get("fix_command")
            if fix and st["fixes"] < self.MAX_FIXES:
                st["fixes"] += 1
                result = self.run(fix)
                if self.check(server["host"], server["port"]):
                    self.alert(f"{name}: fix chala, ab online hai.")
                    st.update(up=True, fails=0, fixes=0)
                else:
                    self.alert(f"{name}: fix {st['fixes']}/{self.MAX_FIXES} ke baad bhi offline. {result[:150]}")
                    if st["fixes"] == self.MAX_FIXES:
                        self.alert(f"{name}: ab main ruk raha hoon, tum dekho.")

    def loop(self):
        while not self.stop.is_set():
            try:
                self.once()
            except Exception as exc:  # guard chup-chaap marna nahi chahiye
                self.alert(f"Guard error: {exc}")
            self.stop.wait(60)

    def start(self):
        threading.Thread(target=self.loop, daemon=True).start()
