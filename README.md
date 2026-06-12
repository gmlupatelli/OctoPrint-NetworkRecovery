# OctoPrint-NetworkRecovery

![GitHub top language](https://img.shields.io/github/languages/top/gmlupatelli/OctoPrint-NetworkRecovery.svg)
![GitHub last commit](https://img.shields.io/github/last-commit/gmlupatelli/OctoPrint-NetworkRecovery.svg)
![License](https://img.shields.io/github/license/gmlupatelli/OctoPrint-NetworkRecovery.svg?style=flat)

#### Monitors OctoPrint network connectivity and automatically recovers from network failures

**Author:** Gustavo Lupatelli  
**Derived from:** [OctoPrint-NetworkHealth](https://github.com/jonfairbanks/OctoPrint-NetworkHealth) by Jon Fairbanks

### Features

- **Progressive Recovery**: Multi-stage recovery system that escalates recovery attempts
- **Stage 1 - Interface Reset**: Resets network interfaces using `ip link down/up` commands
- **Stage 2 - Service Restart**: Restarts network services (configurable command)
- **Stage 3 - System Reboot**: Gracefully reboots the system if network cannot be restored
- **Print Safety**: Prevents reboot during active or paused prints
- **Fully Configurable**: Adjust delays, enable/disable stages, and customize recovery commands
- **Real-time Monitoring**: Continuously monitors network connectivity with configurable check interval

### About This Project

Network Recovery is a substantial enhancement of the original [OctoPrint-NetworkHealth](https://github.com/jonfairbanks/OctoPrint-NetworkHealth) plugin. Major improvements include:

- **Progressive Recovery Stages**: Extended from simple interface reset to a three-stage recovery process
- **Configurable Commands**: Users can customize network restart and reboot commands
- **Print-Safe Reboots**: Prevents system reboot during active or paused print jobs
- **Comprehensive Settings UI**: New Jinja2 settings template for easy configuration
- **State Management**: Proper tracking of recovery attempts and network status
- **Enhanced Logging**: Better error handling and diagnostic logging

This is derivative work that maintains the spirit of the original plugin while adding substantial new functionality.

### Configuration

The plugin requires sudo permissions for network recovery commands. To enable passwordless execution, update `/etc/sudoers` using `visudo`:

```sudoers
octoprint ALL=(ALL) NOPASSWD: /sbin/ip
octoprint ALL=(ALL) NOPASSWD: /bin/systemctl
octoprint ALL=(ALL) NOPASSWD: /sbin/reboot
```

Or use these commands:
```bash
echo 'octoprint ALL=(ALL) NOPASSWD: /sbin/ip' | sudo tee /etc/sudoers.d/octoprint-network
echo 'octoprint ALL=(ALL) NOPASSWD: /bin/systemctl' | sudo tee -a /etc/sudoers.d/octoprint-network
echo 'octoprint ALL=(ALL) NOPASSWD: /sbin/reboot' | sudo tee -a /etc/sudoers.d/octoprint-network
```

### Settings

Configure the following options in the OctoPrint plugin settings:

- **Enable Network Recovery**: Toggle plugin on/off
- **Check Interval**: How often to check connectivity (default: 180 seconds)
- **Stage Delays**: Customize when each recovery stage triggers:
  - Interface Reset: 60 seconds after failure
  - Network Restart: 300 seconds after failure
  - System Reboot: 600 seconds after failure
- **Custom Commands**: Define your own network restart and reboot commands

### Setup

Install via the bundled [Plugin Manager](https://docs.octoprint.org/en/master/bundledplugins/pluginmanager.html)
or manually using this URL:

  https://github.com/gmlupatelli/OctoPrint-NetworkRecovery/archive/master.zip

### Requirements

- OctoPrint running on Linux
- sudo permissions for network and reboot commands
- `iproute2` package (usually pre-installed on Raspbian/Armbian)
