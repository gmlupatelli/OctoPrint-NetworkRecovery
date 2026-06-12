import os
import time
import octoprint.plugin
from octoprint.util import RepeatedTimer


class NetworkRecoveryPlugin(
    octoprint.plugin.StartupPlugin,
    octoprint.plugin.ShutdownPlugin,
    octoprint.plugin.SettingsPlugin,
    octoprint.plugin.TemplatePlugin,
    octoprint.plugin.RestartNeedingPlugin
):
    def __init__(self):
        self._timer = None
        self._recovery_state = None
        self._downtime_start = None
        self._stages_triggered = set()

    def get_settings_defaults(self):
        return dict(
            enabled=True,
            check_interval=180,
            interface_reset_enabled=True,
            interface_reset_delay=60,
            interface_reset_command="sudo ip link set wlan0 down && sudo ip link set wlan0 up && sudo ip link set eth0 down && sudo ip link set eth0 up",
            network_restart_enabled=True,
            network_restart_delay=300,
            reboot_enabled=True,
            reboot_delay=600,
            network_restart_command="sudo systemctl restart networking && sudo systemctl restart dhcpcd",
            reboot_command="sudo reboot"
        )

    def get_template_configs(self):
        return [
            dict(
                type="settings",
                name="Network Recovery Settings",
                custom_bindings=True,
                template="networkrecovery_settings.jinja2"
            )
        ]

    def on_after_startup(self):
        self._logger.info("Network Recovery plugin starting up...")
        if self._settings.get_boolean(["enabled"]):
            check_interval = self._settings.get_int(["check_interval"])
            self._timer = RepeatedTimer(check_interval, self._check_network)
            self._timer.start()
            self._logger.info(f"Network monitoring started with {check_interval}s interval")

    def on_shutdown(self):
        if self._timer:
            self._timer.cancel()
            self._logger.info("Network monitoring stopped")

    def _check_network(self):
        try:
            if self.check_ping():
                if self._recovery_state is not None:
                    self._logger.info("Network connection restored")
                self._reset_recovery_state()
            else:
                self._handle_network_failure()
        except Exception:
            self._logger.exception("Error during network health check")

    def _handle_network_failure(self):
        if self._recovery_state is None:
            self._downtime_start = time.time()
            self._recovery_state = "initializing"
            self._stages_triggered = set()
            self._logger.error("Network connection lost - initiating recovery sequence")

        downtime = time.time() - self._downtime_start

        if self._should_trigger_stage("interface_reset", downtime):
            self._trigger_interface_reset()

        if self._should_trigger_stage("network_restart", downtime):
            self._trigger_network_restart()

        if self._should_trigger_stage("reboot", downtime):
            if not self._is_print_active():
                self._trigger_reboot()
            else:
                self._logger.warning("Print in progress - delaying reboot until idle")

    def _should_trigger_stage(self, stage_name, downtime):
        if stage_name in self._stages_triggered:
            return False

        if stage_name == "interface_reset":
            return (
                self._settings.get_boolean(["interface_reset_enabled"]) and
                downtime >= self._settings.get_int(["interface_reset_delay"])
            )
        elif stage_name == "network_restart":
            return (
                self._settings.get_boolean(["network_restart_enabled"]) and
                downtime >= self._settings.get_int(["network_restart_delay"])
            )
        elif stage_name == "reboot":
            return (
                self._settings.get_boolean(["reboot_enabled"]) and
                downtime >= self._settings.get_int(["reboot_delay"])
            )
        return False

    def _trigger_interface_reset(self):
        self._logger.warning("Triggering interface reset...")
        try:
            cmd = self._settings.get(["interface_reset_command"])
            os.system(cmd)
            self._stages_triggered.add("interface_reset")
            self._logger.info("Interface reset completed")
        except Exception:
            self._logger.exception("Failed to reset network interface")

    def _trigger_network_restart(self):
        self._logger.warning("Triggering network service restart...")
        try:
            cmd = self._settings.get(["network_restart_command"])
            os.system(cmd)
            self._stages_triggered.add("network_restart")
            self._logger.info("Network restart completed")
        except Exception:
            self._logger.exception("Failed to restart network service")

    def _trigger_reboot(self):
        self._logger.error("Network recovery failed - initiating reboot...")
        try:
            cmd = self._settings.get(["reboot_command"])
            os.system(cmd)
            self._stages_triggered.add("reboot")
            self._logger.info("Reboot command issued")
        except Exception:
            self._logger.exception("Failed to trigger reboot")

    def _is_print_active(self):
        try:
            printer = self._printer
            return (
                printer is not None and
                printer.is_printing() or printer.is_paused()
            )
        except Exception:
            self._logger.warning("Could not determine print status, assuming idle")
            return False

    def _reset_recovery_state(self):
        self._recovery_state = None
        self._downtime_start = None
        self._stages_triggered = set()

    def default_gateway(self):
        import socket
        import struct
        try:
            with open("/proc/net/route") as fh:
                for line in fh:
                    fields = line.strip().split()
                    if fields[1] != '00000000' or not int(fields[3], 16) & 2:
                        continue
                    return socket.inet_ntoa(struct.pack("<L", int(fields[2], 16)))
        except Exception:
            self._logger.warning("Could not determine default gateway")
            return None

    def check_ping(self):
        hostname = self.default_gateway()
        if hostname is None:
            self._logger.debug("Using 8.8.8.8 as fallback for ping check")
            hostname = "8.8.8.8"

        response = os.system(f"ping -c 1 -W 2 {hostname} > /dev/null 2>&1")
        return response == 0

    def get_update_information(self):
        return dict(
            networkrecovery=dict(
                displayName=self._plugin_name,
                displayVersion=self._plugin_version,
                type="github_release",
                current=self._plugin_version,
                user="gmlupatelli",
                repo="OctoPrint-NetworkRecovery",
                pip="https://github.com/gmlupatelli/OctoPrint-NetworkRecovery/archive/{target}.zip"
            )
        )


__plugin_name__ = "Network Recovery"
__plugin_version__ = "0.0.2"
__plugin_description__ = "Monitors network connectivity and automatically recovers with progressive recovery stages"
__plugin_pythoncompat__ = ">=2.7,<4"


def __plugin_check__():
    import sys

    if not sys.platform.startswith("linux"):
        import logging
        logging.getLogger("octoprint.plugins.networkrecovery").error(
            "Cannot run this plugin under anything but Linux"
        )
        return False

    return True


def __plugin_load__():
    global __plugin_implementation__
    global __plugin_hooks__

    __plugin_implementation__ = NetworkRecoveryPlugin()
    __plugin_hooks__ = {
        "octoprint.plugin.softwareupdate.check_config": __plugin_implementation__.get_update_information
    }
