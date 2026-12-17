import json
import re
import shutil
import shlex

from pathlib import Path
from datetime import datetime


# ==================================================
# CONFIGURATION
# ==================================================

OUTPUT_DIRECTORY = Path(__file__).resolve().parent

OUTPUT_FILENAME = "BlueCore_Archon_Kali_Library.json"

APP_VERSION = "1.0.0"
SCHEMA_VERSION = 1

MAX_PROFILES = 500
MAX_COMMANDS = 10000
MAX_FILE_SIZE = 10 * 1024 * 1024

INSTALLED_ONLY = True

COLORS = {
    "System": "#17527a",
    "Network": "#164d65",
    "Forensics": "#61458a",
    "Files": "#286347",
    "Development": "#795326",
    "Hardware": "#46566b",
    "Cryptography": "#365d78",
    "Media": "#75475f",
}

DEFAULT_COLOR = "#142c40"

VARIABLE_PATTERN = re.compile(
    r"\{([A-Za-z_][A-Za-z0-9_]*)\}"
)

profiles = []
skipped = []


# ==================================================
# PROFILE GENERATOR
# ==================================================

def add_profile(name, executable, category, commands):

    if INSTALLED_ONLY and not shutil.which(executable):
        skipped.append(name)
        return

    records = []

    for title, command, description in commands:

        shlex.split(command)

        variables = list(dict.fromkeys(
            VARIABLE_PATTERN.findall(command)
        ))

        records.append({
            "name": title,
            "command": command,
            "description": description,
            "working_directory": "",
            "variables": variables,
            "favorite": False,
            "appearance": {
                "color": COLORS.get(
                    category,
                    DEFAULT_COLOR
                ),
                "icon": "None"
            }
        })

    profiles.append({
        "name": name,
        "commands": records
    })


# ==================================================
# SYSTEM ADMINISTRATION
# ==================================================

add_profile("System - Disk Free", "df", "System", [
    ("Disk usage", "df -h", "Display filesystem usage."),
    ("Filesystem types", "df -Th", "Display filesystem types."),
    ("Inode usage", "df -ih", "Display inode utilization."),
])

add_profile("System - Disk Usage", "du", "System", [
    ("Directory size", 'du -sh "{directory}"', "Calculate directory size."),
    ("Directory breakdown", 'du -h --max-depth=1 "{directory}"', "Display subdirectory sizes."),
])

add_profile("System - Free Memory", "free", "System", [
    ("Memory overview", "free -h", "Display RAM and swap usage."),
    ("Detailed memory", "free -wh", "Display detailed memory statistics."),
])

add_profile("System - Processes", "ps", "System", [
    ("All processes", "ps aux", "Display running processes."),
    ("Process tree", "ps -ef --forest", "Display process hierarchy."),
    ("CPU usage", "ps aux --sort=-%cpu", "Sort processes by CPU usage."),
    ("Memory usage", "ps aux --sort=-%mem", "Sort processes by memory usage."),
])

add_profile("System - Systemctl", "systemctl", "System", [
    ("Running services", "systemctl list-units --type=service --state=running --no-pager", "Display running services."),
    ("Failed services", "systemctl --failed --no-pager", "Display failed services."),
    ("Service status", 'systemctl status "{service}" --no-pager', "Inspect a service."),
    ("Installed services", "systemctl list-unit-files --type=service --no-pager", "Display service inventory."),
])

add_profile("System - Journalctl", "journalctl", "System", [
    ("Recent logs", "journalctl -n 100 --no-pager", "Display recent system logs."),
    ("Current boot", "journalctl -b --no-pager", "Display current boot logs."),
    ("Recent errors", "journalctl -p err -n 100 --no-pager", "Display recent errors."),
    ("Service logs", 'journalctl -u "{service}" -n 100 --no-pager', "Inspect service logs."),
])

add_profile("System - Uname", "uname", "System", [
    ("System information", "uname -a", "Display kernel information."),
    ("Kernel release", "uname -r", "Display kernel release."),
    ("Architecture", "uname -m", "Display hardware architecture."),
])

add_profile("System - Uptime", "uptime", "System", [
    ("System uptime", "uptime", "Display uptime and load."),
    ("Readable uptime", "uptime -p", "Display readable uptime."),
    ("Boot time", "uptime -s", "Display system boot time."),
])

add_profile("System - Dpkg", "dpkg", "System", [
    ("Installed packages", "dpkg -l", "Display package inventory."),
    ("Package information", 'dpkg -s "{package}"', "Inspect installed package."),
    ("Package files", 'dpkg -L "{package}"', "Display installed package files."),
])

add_profile("System - APT Cache", "apt-cache", "System", [
    ("Search packages", 'apt-cache search "{keyword}"', "Search package metadata."),
    ("Package policy", 'apt-cache policy "{package}"', "Inspect package versions."),
    ("Package details", 'apt-cache show "{package}"', "Display package metadata."),
])


# ==================================================
# HARDWARE
# ==================================================

add_profile("Hardware - LSCPU", "lscpu", "Hardware", [
    ("CPU information", "lscpu", "Display processor information."),
    ("CPU topology", "lscpu -e", "Display processor topology."),
])

add_profile("Hardware - LSPCI", "lspci", "Hardware", [
    ("PCI devices", "lspci", "Display PCI hardware."),
    ("PCI identifiers", "lspci -nn", "Display device identifiers."),
    ("Kernel drivers", "lspci -k", "Display hardware drivers."),
    ("PCI topology", "lspci -t", "Display PCI device tree."),
])

add_profile("Hardware - LSUSB", "lsusb", "Hardware", [
    ("USB devices", "lsusb", "Display connected USB devices."),
    ("USB topology", "lsusb -t", "Display USB device tree."),
])

add_profile("Hardware - LSBLK", "lsblk", "Hardware", [
    ("Storage devices", "lsblk", "Display block devices."),
    ("Filesystems", "lsblk -f", "Display filesystem information."),
    ("Storage details", "lsblk -o NAME,SIZE,TYPE,MODEL,TRAN,MOUNTPOINTS", "Display storage details."),
])

add_profile("Hardware - Sensors", "sensors", "Hardware", [
    ("Temperature sensors", "sensors", "Display hardware sensor readings."),
    ("Raw sensor values", "sensors -u", "Display raw sensor measurements."),
])

add_profile("Hardware - UPower", "upower", "Hardware", [
    ("Power devices", "upower -e", "Display power devices."),
    ("Power information", "upower -d", "Display battery and power information."),
])


# ==================================================
# LOCAL NETWORK DIAGNOSTICS
# ==================================================

add_profile("Network - IP", "ip", "Network", [
    ("Network interfaces", "ip address show", "Display local interface addresses."),
    ("Interface statistics", "ip -s link show", "Display interface statistics."),
    ("Routing table", "ip route show", "Display IPv4 routing table."),
    ("IPv6 routes", "ip -6 route show", "Display IPv6 routing table."),
    ("Neighbor cache", "ip neigh show", "Display existing neighbor cache."),
])

add_profile("Network - SS", "ss", "Network", [
    ("Listening sockets", "ss -tuln", "Display local listening sockets."),
    ("TCP connections", "ss -tn", "Display local TCP connections."),
    ("Socket summary", "ss -s", "Display socket statistics."),
    ("Local Unix sockets", "ss -xl", "Display local Unix sockets."),
])

add_profile("Network - NetworkManager", "nmcli", "Network", [
    ("Device status", "nmcli device status", "Display network device status."),
    ("Active connections", "nmcli connection show --active", "Display active connections."),
    ("Saved connections", "nmcli connection show", "Display saved connections."),
    ("General status", "nmcli general status", "Display NetworkManager status."),
])

add_profile("Network - Ping", "ping", "Network", [
    ("Localhost test", "ping -c 4 127.0.0.1", "Test local IPv4 connectivity."),
    ("IPv6 localhost", "ping -6 -c 4 ::1", "Test local IPv6 connectivity."),
])

add_profile("Network - WireGuard", "wg", "Network", [
    ("VPN status", "wg show", "Display WireGuard status when permissions allow."),
    ("WireGuard version", "wg --version", "Display installed version."),
])


# ==================================================
# PACKET FILE ANALYSIS
# ==================================================

add_profile("Kali - Wireshark", "wireshark", "Forensics", [
    ("Launch Wireshark", "wireshark", "Open Wireshark."),
    ("Open capture file", 'wireshark -r "{capture_file}"', "Open an existing packet capture."),
    ("Version", "wireshark --version", "Display installed version."),
])

add_profile("Kali - Tcpdump", "tcpdump", "Forensics", [
    ("Read capture file", 'tcpdump -nn -r "{capture_file}"', "Inspect an existing capture file."),
    ("Detailed capture output", 'tcpdump -nn -vv -r "{capture_file}"', "Display detailed offline packet information."),
    ("First 50 packets", 'tcpdump -nn -c 50 -r "{capture_file}"', "Inspect the first 50 saved packets."),
    ("Version", "tcpdump --version", "Display installed version."),
])

add_profile("Kali - TShark", "tshark", "Forensics", [
    ("Read capture", 'tshark -n -r "{capture_file}"', "Inspect an existing capture."),
    ("Protocol hierarchy", 'tshark -n -r "{capture_file}" -q -z io,phs', "Display protocol statistics."),
    ("Packet statistics", 'tshark -n -r "{capture_file}" -q -z io,stat,1', "Display offline packet statistics."),
    ("Version", "tshark --version", "Display installed version."),
])

add_profile("Kali - Capinfos", "capinfos", "Forensics", [
    ("Capture information", 'capinfos "{capture_file}"', "Display capture metadata and statistics."),
    ("Capture hashes", 'capinfos -H "{capture_file}"', "Calculate capture file hashes."),
])

add_profile("Kali - Dumpcap", "dumpcap", "Forensics", [
    ("Available interfaces", "dumpcap -D", "Display available capture interfaces."),
    ("Version", "dumpcap --version", "Display installed version."),
])


# ==================================================
# DIGITAL FORENSICS
# ==================================================

add_profile("Kali - ExifTool", "exiftool", "Forensics", [
    ("Read metadata", 'exiftool "{file}"', "Inspect file metadata."),
    ("Detailed metadata", 'exiftool -a -G1 -s "{file}"', "Display grouped metadata."),
    ("JSON metadata", 'exiftool -j "{file}"', "Display metadata as JSON."),
    ("Supported formats", "exiftool -listf", "Display supported file formats."),
])

add_profile("Kali - File", "file", "Forensics", [
    ("Identify file", 'file "{file}"', "Identify file type."),
    ("MIME type", 'file --mime-type "{file}"', "Display MIME type."),
    ("Detailed identification", 'file -k "{file}"', "Continue file identification tests."),
])

add_profile("Kali - Strings", "strings", "Forensics", [
    ("Extract strings", 'strings "{file}"', "Display printable strings."),
    ("Strings with offsets", 'strings -t x "{file}"', "Display strings and hexadecimal offsets."),
    ("Long strings", 'strings -n 12 "{file}"', "Display strings of at least 12 characters."),
])

add_profile("Kali - Hexdump", "hexdump", "Forensics", [
    ("Hexadecimal view", 'hexdump -C "{file}"', "Display file contents in hexadecimal."),
    ("First 512 bytes", 'hexdump -C -n 512 "{file}"', "Inspect the file header."),
])

add_profile("Kali - Sleuth Kit MMLS", "mmls", "Forensics", [
    ("Partition layout", 'mmls "{disk_image}"', "Inspect a disk image partition table."),
    ("Version", "mmls -V", "Display installed version."),
])

add_profile("Kali - Sleuth Kit FSSTAT", "fsstat", "Forensics", [
    ("Filesystem information", 'fsstat "{filesystem_image}"', "Inspect filesystem metadata."),
    ("Partition filesystem", 'fsstat -o "{sector_offset}" "{disk_image}"', "Inspect a filesystem at a specified sector offset."),
])

add_profile("Kali - Sleuth Kit FLS", "fls", "Forensics", [
    ("List image files", 'fls "{filesystem_image}"', "List filesystem image entries."),
    ("Recursive listing", 'fls -r "{filesystem_image}"', "List image entries recursively."),
])

add_profile("Kali - Binwalk", "binwalk", "Forensics", [
    ("Inspect file signatures", 'binwalk "{file}"', "Identify embedded file signatures without extraction."),
])


# ==================================================
# HASHES AND FILE INTEGRITY
# ==================================================

for executable, name in [
    ("sha256sum", "SHA-256"),
    ("sha512sum", "SHA-512"),
    ("sha1sum", "SHA-1"),
    ("md5sum", "MD5"),
]:
    add_profile(
        f"Cryptography - {name}",
        executable,
        "Cryptography",
        [
            (
                "Calculate checksum",
                f'{executable} "{{file}}"',
                f"Calculate {name} file checksum."
            ),
            (
                "Verify checksum manifest",
                f'{executable} -c "{{manifest}}"',
                "Verify files against an existing checksum manifest."
            ),
        ]
    )

add_profile("Kali - Hashdeep", "hashdeep", "Cryptography", [
    ("Hash file", 'hashdeep "{file}"', "Calculate file hashes."),
    ("Hash directory", 'hashdeep -r "{directory}"', "Calculate hashes recursively."),
])

add_profile("Cryptography - OpenSSL", "openssl", "Cryptography", [
    ("Version information", "openssl version -a", "Display OpenSSL build information."),
    ("Certificate information", 'openssl x509 -in "{certificate}" -text -noout', "Inspect a local certificate."),
    ("SHA-256 digest", 'openssl dgst -sha256 "{file}"', "Calculate file digest."),
    ("Supported digests", "openssl list -digest-algorithms", "Display supported digest algorithms."),
])


# ==================================================
# FILE MANAGEMENT
# ==================================================

add_profile("Files - LS", "ls", "Files", [
    ("List directory", 'ls -lah "{directory}"', "Display directory contents."),
    ("Sort by size", 'ls -lahS "{directory}"', "Sort files by size."),
    ("Sort by time", 'ls -laht "{directory}"', "Sort files by modification time."),
])

add_profile("Files - Tree", "tree", "Files", [
    ("Directory tree", 'tree -L 3 "{directory}"', "Display directory structure."),
    ("Directory tree with hidden files", 'tree -a -L 3 "{directory}"', "Include hidden files."),
])

add_profile("Files - Stat", "stat", "Files", [
    ("File information", 'stat "{file}"', "Display file attributes."),
    ("Filesystem information", 'stat -f "{file}"', "Display filesystem attributes."),
])

add_profile("Files - Find", "find", "Files", [
    ("Find by name", 'find "{directory}" -type f -iname "{pattern}"', "Search local files by name."),
    ("Find directories", 'find "{directory}" -type d', "List local directories."),
    ("Find large files", 'find "{directory}" -type f -size +100M', "Find files larger than 100 MiB."),
])

add_profile("Files - Grep", "grep", "Files", [
    ("Search text", 'grep -n -- "{text}" "{file}"', "Search a local text file."),
    ("Case-insensitive search", 'grep -in -- "{text}" "{file}"', "Search without case sensitivity."),
])

add_profile("Files - ZIP", "unzip", "Files", [
    ("Archive contents", 'unzip -l "{archive}"', "List ZIP archive contents."),
    ("Verify archive", 'unzip -t "{archive}"', "Test ZIP archive integrity."),
])

add_profile("Files - TAR", "tar", "Files", [
    ("Archive contents", 'tar -tf "{archive}"', "List TAR archive contents."),
    ("Detailed archive contents", 'tar -tvf "{archive}"', "Display archive entry details."),
])


# ==================================================
# DEVELOPMENT AND BINARY INSPECTION
# ==================================================

add_profile("Development - Python", "python3", "Development", [
    ("Python version", "python3 --version", "Display Python version."),
    ("Check Python syntax", 'python3 -m py_compile "{file}"', "Compile-check Python source."),
    ("Installed Python packages", "python3 -m pip list", "Display installed Python packages."),
])

add_profile("Development - Git", "git", "Development", [
    ("Repository status", 'git -C "{repository}" status', "Inspect repository status."),
    ("Commit history", 'git -C "{repository}" log --oneline -20', "Display recent commits."),
    ("Local changes", 'git -C "{repository}" diff', "Display working tree changes."),
    ("Branches", 'git -C "{repository}" branch -a', "Display known branches."),
])

add_profile("Development - Readelf", "readelf", "Development", [
    ("ELF header", 'readelf -h "{binary}"', "Inspect ELF header."),
    ("ELF sections", 'readelf -S "{binary}"', "Display ELF sections."),
    ("ELF symbols", 'readelf -s "{binary}"', "Display symbol table."),
    ("Dynamic information", 'readelf -d "{binary}"', "Display dynamic linking metadata."),
])

add_profile("Development - Objdump", "objdump", "Development", [
    ("Binary information", 'objdump -f "{binary}"', "Display object file information."),
    ("Section headers", 'objdump -h "{binary}"', "Display section headers."),
    ("Disassembly", 'objdump -d "{binary}"', "Inspect local binary instructions."),
])

add_profile("Kali - Ghidra", "ghidra", "Development", [
    ("Launch Ghidra", "ghidra", "Open the Ghidra analysis environment."),
])


# ==================================================
# MEDIA ANALYSIS
# ==================================================

add_profile("Media - FFprobe", "ffprobe", "Media", [
    ("Media information", 'ffprobe -hide_banner "{file}"', "Inspect media properties."),
    ("Stream information", 'ffprobe -v error -show_streams "{file}"', "Display media stream details."),
    ("JSON information", 'ffprobe -v error -show_format -show_streams -of json "{file}"', "Display media metadata as JSON."),
])

add_profile("Media - MediaInfo", "mediainfo", "Media", [
    ("Media information", 'mediainfo "{file}"', "Inspect media properties."),
    ("Full media information", 'mediainfo --Full "{file}"', "Display detailed media information."),
])


# ==================================================
# VALIDATE AND EXPORT
# ==================================================

def export_library():

    profiles.sort(
        key=lambda profile: profile["name"].casefold()
    )

    command_count = sum(
        len(profile["commands"])
        for profile in profiles
    )

    assert 0 < len(profiles) <= MAX_PROFILES
    assert 0 < command_count <= MAX_COMMANDS

    names = set()

    for profile in profiles:

        name = profile["name"].casefold()

        assert name not in names
        names.add(name)

        assert len(profile["name"]) <= 100

        for command in profile["commands"]:

            assert len(command["name"]) <= 100
            assert command["command"].strip()
            assert len(command["command"]) <= 32768

            assert command["variables"] == list(
                dict.fromkeys(
                    VARIABLE_PATTERN.findall(
                        command["command"]
                    )
                )
            )

    payload = {
        "format": "bluecore-archon",
        "schema_version": SCHEMA_VERSION,
        "application_version": APP_VERSION,
        "exported_at": datetime.now().astimezone().isoformat(),
        "scope": "all_profiles",
        "profile_count": len(profiles),
        "command_count": command_count,
        "profiles": profiles
    }

    content = json.dumps(
        payload,
        indent=2,
        ensure_ascii=False
    ) + "\n"

    encoded = content.encode("utf-8")

    assert len(encoded) <= MAX_FILE_SIZE

    output = OUTPUT_DIRECTORY / OUTPUT_FILENAME
    temporary = output.with_suffix(".json.tmp")

    temporary.write_bytes(encoded)

    assert json.loads(
        temporary.read_text(encoding="utf-8")
    ) == payload

    temporary.replace(output)

    print()
    print("=" * 52)
    print(" BLUECORE ARCHON - KALI TOOL LIBRARY")
    print("=" * 52)
    print(f"Profiles: {len(profiles)}")
    print(f"Commands: {command_count}")
    print(f"Unavailable tools: {len(skipped)}")
    print(f"File size: {len(encoded):,} bytes")
    print()

    for profile in profiles:
        print(
            f'{profile["name"]:<38}'
            f'{len(profile["commands"]):>3} commands'
        )

    if skipped:
        print("\nSkipped unavailable tools:")

        for name in skipped:
            print(f" - {name}")

    print()
    print(f"Output: {output}")
    print("JSON validation: PASSED")
    print("No commands executed.")
    print("=" * 52)


if __name__ == "__main__":
    export_library()
