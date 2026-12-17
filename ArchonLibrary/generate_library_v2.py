import json
import re
import shlex
import shutil

from pathlib import Path
from datetime import datetime


# ==================================================
# CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parent

BASE_LIBRARY = ROOT / "BlueCore_Archon_Kali_Library.json"
OUTPUT = ROOT / "BlueCore_Archon_Kali_Library_V2.json"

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
    "Defensive": "#285c50",
    "Recovery": "#805b35",
}

VARIABLE_PATTERN = re.compile(
    r"\{([A-Za-z_][A-Za-z0-9_]*)\}"
)

base = json.loads(
    BASE_LIBRARY.read_text(encoding="utf-8")
)

existing_names = {
    p["name"].casefold()
    for p in base["profiles"]
}

profiles = []
skipped = []


# ==================================================
# PROFILE GENERATOR
# ==================================================

def add_profile(name, executable, category, commands):

    if name.casefold() in existing_names:
        raise ValueError(f"Duplicate profile: {name}")

    if INSTALLED_ONLY and not shutil.which(executable):
        skipped.append(name)
        return

    records = []

    for title, command, description in commands:

        arguments = shlex.split(command)

        if not arguments:
            raise ValueError(f"Empty command: {title}")

        if arguments[0] != executable:
            raise ValueError(f"Executable mismatch: {title}")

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
                "color": COLORS[category],
                "icon": "None"
            }
        })

    profiles.append({
        "name": name,
        "commands": records
    })

    existing_names.add(name.casefold())


# ==================================================
# SYSTEM MONITORING
# ==================================================

add_profile("System - VMStat", "vmstat", "System", [
    ("Memory statistics", "vmstat -s", "Display memory and system counters."),
    ("Live monitoring", "vmstat 1 10", "Collect ten system measurements."),
    ("Disk statistics", "vmstat -d", "Display disk statistics."),
])

add_profile("System - IOStat", "iostat", "System", [
    ("CPU and disk usage", "iostat", "Display CPU and storage utilization."),
    ("Extended disk statistics", "iostat -xz 1 5", "Collect extended disk measurements."),
])

add_profile("System - MPStat", "mpstat", "System", [
    ("CPU statistics", "mpstat -P ALL", "Display statistics for every processor."),
    ("Live CPU monitoring", "mpstat -P ALL 1 5", "Collect five CPU measurements."),
])

add_profile("System - PIDStat", "pidstat", "System", [
    ("Process CPU usage", "pidstat 1 5", "Monitor process CPU utilization."),
    ("Process memory usage", "pidstat -r 1 5", "Monitor process memory usage."),
    ("Process disk usage", "pidstat -d 1 5", "Monitor process disk activity."),
])

add_profile("System - Top", "top", "System", [
    ("Process snapshot", "top -b -n 1", "Display a process snapshot."),
    ("Memory sorted", "top -b -n 1 -o %MEM", "Sort processes by memory usage."),
    ("CPU sorted", "top -b -n 1 -o %CPU", "Sort processes by CPU usage."),
])

add_profile("System - HTop", "htop", "System", [
    ("Launch HTop", "htop", "Open interactive monitoring in a native terminal."),
    ("Version", "htop --version", "Display installed version."),
])

add_profile("System - LSOF", "lsof", "System", [
    ("Open files", "lsof -nP", "Display open files."),
    ("Process files", 'lsof -nP -p "{pid}"', "Display files opened by a process."),
    ("File usage", 'lsof -- "{file}"', "Identify processes using a file."),
    ("Local listening sockets", "lsof -nP -iTCP -sTCP:LISTEN", "Display local TCP listeners."),
])

add_profile("System - Login History", "last", "System", [
    ("Recent logins", "last -n 30", "Display recent login records."),
    ("Reboot history", "last reboot -n 20", "Display recent system reboots."),
])

add_profile("System - Who", "who", "System", [
    ("Logged-in users", "who", "Display current login sessions."),
    ("Boot information", "who -b", "Display last system boot."),
    ("Session details", "who -a", "Display available session information."),
])

add_profile("System - Timedatectl", "timedatectl", "System", [
    ("Time configuration", "timedatectl status", "Display clock and timezone settings."),
    ("Available timezones", "timedatectl list-timezones", "Display available timezones."),
])

add_profile("System - Hostnamectl", "hostnamectl", "System", [
    ("Host information", "hostnamectl status", "Display host and operating system information."),
])

add_profile("System - Loginctl", "loginctl", "System", [
    ("User sessions", "loginctl list-sessions --no-pager", "Display active sessions."),
    ("User inventory", "loginctl list-users --no-pager", "Display logged-in users."),
    ("Session details", 'loginctl session-status "{session}" --no-pager', "Inspect a local session."),
])

add_profile("System - Getent", "getent", "System", [
    ("Local users", "getent passwd", "Display configured account records."),
    ("Local groups", "getent group", "Display configured groups."),
    ("Account information", 'getent passwd "{username}"', "Inspect an account record."),
])

add_profile("System - Systemd Analyze", "systemd-analyze", "System", [
    ("Boot duration", "systemd-analyze time", "Display boot timing."),
    ("Startup performance", "systemd-analyze blame --no-pager", "Display service startup durations."),
    ("Critical boot chain", "systemd-analyze critical-chain --no-pager", "Inspect boot dependencies."),
    ("Service security", 'systemd-analyze security "{service}" --no-pager', "Review local service hardening."),
])


# ==================================================
# HARDWARE AND STORAGE
# ==================================================

add_profile("Hardware - LSHW", "lshw", "Hardware", [
    ("Hardware summary", "lshw -short", "Display hardware inventory."),
    ("Hardware tree", "lshw -businfo", "Display hardware bus information."),
    ("Storage hardware", "lshw -class storage", "Display storage controllers."),
])

add_profile("Hardware - Dmidecode", "dmidecode", "Hardware", [
    ("BIOS information", "dmidecode -t bios", "Inspect BIOS information when permitted."),
    ("System information", "dmidecode -t system", "Inspect system firmware records."),
    ("Memory information", "dmidecode -t memory", "Inspect memory hardware records."),
])

add_profile("Hardware - SMART", "smartctl", "Hardware", [
    ("Available drives", "smartctl --scan", "List supported storage devices."),
    ("Drive information", 'smartctl -i "{device}"', "Inspect storage device identity."),
    ("Drive health", 'smartctl -H "{device}"', "Inspect SMART health status."),
    ("SMART attributes", 'smartctl -A "{device}"', "Display storage health attributes."),
])

add_profile("Hardware - NVMe", "nvme", "Hardware", [
    ("NVMe inventory", "nvme list", "Display NVMe storage devices."),
    ("NVMe health", 'nvme smart-log "{device}"', "Inspect NVMe health information."),
    ("Controller information", 'nvme id-ctrl "{device}"', "Inspect controller information."),
])

add_profile("Hardware - USB Devices", "usb-devices", "Hardware", [
    ("USB inventory", "usb-devices", "Display detailed USB device records."),
])

add_profile("Hardware - RFKill", "rfkill", "Hardware", [
    ("Radio status", "rfkill list", "Display wireless radio block status."),
])

add_profile("Hardware - XRandR", "xrandr", "Hardware", [
    ("Display inventory", "xrandr --query", "Display connected monitors and resolutions."),
    ("Display properties", "xrandr --verbose", "Inspect display properties."),
])

add_profile("Hardware - GLXInfo", "glxinfo", "Hardware", [
    ("Graphics summary", "glxinfo -B", "Display graphics renderer information."),
])

add_profile("Hardware - Findmnt", "findmnt", "Hardware", [
    ("Mounted filesystems", "findmnt", "Display mounted filesystems."),
    ("Mount details", "findmnt -o TARGET,SOURCE,FSTYPE,OPTIONS", "Display filesystem mount options."),
    ("Path mount information", 'findmnt -T "{path}"', "Identify the filesystem containing a path."),
])

add_profile("Hardware - Block ID", "blkid", "Hardware", [
    ("Filesystem identifiers", "blkid", "Display available filesystem identifiers."),
    ("Device identifier", 'blkid "{device}"', "Inspect a specified block device."),
])


# ==================================================
# LOCAL NETWORK DIAGNOSTICS
# ==================================================

add_profile("Network - Ethtool", "ethtool", "Network", [
    ("Interface information", 'ethtool "{interface}"', "Display Ethernet interface properties."),
    ("Driver information", 'ethtool -i "{interface}"', "Display network driver information."),
    ("Interface statistics", 'ethtool -S "{interface}"', "Display interface counters."),
])

add_profile("Network - IW", "iw", "Network", [
    ("Wireless interfaces", "iw dev", "Display local wireless interfaces."),
    ("Wireless capabilities", "iw list", "Display wireless hardware capabilities."),
    ("Connection information", 'iw dev "{interface}" link', "Inspect the current wireless connection."),
    ("Regulatory information", "iw reg get", "Display wireless regulatory settings."),
])

add_profile("Network - Resolvectl", "resolvectl", "Network", [
    ("DNS configuration", "resolvectl status", "Display local resolver configuration."),
    ("DNS statistics", "resolvectl statistics", "Display resolver statistics."),
])

add_profile("Network - NStat", "nstat", "Network", [
    ("Network counters", "nstat -az", "Display local network protocol counters."),
])

add_profile("Network - Bridge", "bridge", "Network", [
    ("Bridge interfaces", "bridge link show", "Display local bridge interfaces."),
    ("Bridge VLANs", "bridge vlan show", "Display bridge VLAN configuration."),
    ("Forwarding database", "bridge fdb show", "Display local bridge forwarding records."),
])

add_profile("Network - Conntrack", "conntrack", "Network", [
    ("Connection count", "conntrack -C", "Display tracked connection count when permitted."),
    ("Connection statistics", "conntrack -S", "Display connection tracking statistics."),
])

add_profile("Network - ARP", "arp", "Network", [
    ("Existing ARP cache", "arp -an", "Display cached local network neighbors."),
])

add_profile("Network - Netstat", "netstat", "Network", [
    ("Local listening sockets", "netstat -tuln", "Display listening sockets."),
    ("Routing table", "netstat -rn", "Display local routing information."),
    ("Interface statistics", "netstat -i", "Display network interface counters."),
    ("Protocol statistics", "netstat -s", "Display network protocol statistics."),
])


# ==================================================
# DEFENSIVE SECURITY
# ==================================================

add_profile("Defensive - Lynis", "lynis", "Defensive", [
    ("Local system audit", "lynis audit system --quick", "Review local system security configuration."),
    ("Lynis version", "lynis show version", "Display installed version."),
    ("Lynis commands", "lynis show commands", "Display available audit commands."),
])

add_profile("Defensive - UFW", "ufw", "Defensive", [
    ("Firewall status", "ufw status verbose", "Display local firewall status."),
    ("Numbered rules", "ufw status numbered", "Display configured firewall rules."),
])

add_profile("Defensive - NFTables", "nft", "Defensive", [
    ("Firewall ruleset", "nft list ruleset", "Inspect local firewall rules when permitted."),
    ("Firewall tables", "nft list tables", "Display local firewall tables."),
])

add_profile("Defensive - IPTables", "iptables", "Defensive", [
    ("Firewall rules", "iptables -L -n -v", "Display local IPv4 firewall rules."),
    ("Rule definitions", "iptables -S", "Display firewall rule definitions."),
])

add_profile("Defensive - IP6Tables", "ip6tables", "Defensive", [
    ("IPv6 firewall rules", "ip6tables -L -n -v", "Display local IPv6 firewall rules."),
    ("IPv6 rule definitions", "ip6tables -S", "Display IPv6 rule definitions."),
])

add_profile("Defensive - AppArmor", "aa-status", "Defensive", [
    ("AppArmor status", "aa-status", "Display local application confinement status."),
])

add_profile("Defensive - Auditctl", "auditctl", "Defensive", [
    ("Audit subsystem status", "auditctl -s", "Display local audit subsystem status."),
    ("Configured audit rules", "auditctl -l", "Display existing audit rules."),
])

add_profile("Defensive - Fail2ban", "fail2ban-client", "Defensive", [
    ("Service status", "fail2ban-client status", "Display Fail2ban status."),
    ("Jail information", 'fail2ban-client status "{jail}"', "Inspect an existing jail."),
])

add_profile("Defensive - ClamAV", "clamscan", "Defensive", [
    ("Scan local file", 'clamscan "{file}"', "Check a local file for malware without removal."),
    ("Scan directory", 'clamscan -r --infected "{directory}"', "Check local files without deleting them."),
    ("Engine version", "clamscan --version", "Display antivirus engine information."),
])

add_profile("Defensive - Debsums", "debsums", "Defensive", [
    ("Changed package files", "debsums -s", "Report changed package files."),
    ("Verify package", 'debsums "{package}"', "Verify files belonging to an installed package."),
])

add_profile("Defensive - Getcap", "getcap", "Defensive", [
    ("File capabilities", 'getcap "{file}"', "Inspect executable capabilities."),
    ("Directory capabilities", 'getcap -r "{directory}"', "Inspect file capabilities recursively."),
])

add_profile("Defensive - Getfacl", "getfacl", "Defensive", [
    ("Access control list", 'getfacl "{file}"', "Inspect file access permissions."),
    ("Directory ACL inventory", 'getfacl -R "{directory}"', "Inspect directory access control lists."),
])


# ==================================================
# OFFLINE PACKET ANALYSIS
# ==================================================

add_profile("Kali - Editcap", "editcap", "Forensics", [
    ("Supported capture formats", "editcap -F", "Display supported output capture formats."),
    ("Convert capture", 'editcap -F pcapng "{input_file}" "{output_file}"', "Convert an existing capture to a new file."),
    ("Version", "editcap --version", "Display installed version."),
])

add_profile("Kali - Mergecap", "mergecap", "Forensics", [
    ("Merge two captures", 'mergecap -w "{output_file}" "{first_capture}" "{second_capture}"', "Combine two existing capture files into a new file."),
    ("Version", "mergecap --version", "Display installed version."),
])

add_profile("Kali - Text2pcap", "text2pcap", "Forensics", [
    ("Convert hexadecimal capture", 'text2pcap "{input_file}" "{output_file}"', "Convert a hexadecimal packet dump to a capture file."),
    ("Version", "text2pcap --version", "Display installed version."),
])


# ==================================================
# DIGITAL FORENSICS
# ==================================================

add_profile("Kali - Sleuth Kit ISTAT", "istat", "Forensics", [
    ("Inode information", 'istat "{filesystem_image}" "{inode}"', "Inspect filesystem metadata for an inode."),
])

add_profile("Kali - Sleuth Kit ICAT", "icat", "Forensics", [
    ("Inspect inode content", 'icat "{filesystem_image}" "{inode}"', "Read an inode from a local filesystem image."),
])

add_profile("Kali - Sleuth Kit IMGSTAT", "img_stat", "Forensics", [
    ("Disk image information", 'img_stat "{disk_image}"', "Display disk image metadata."),
])

add_profile("Kali - Sleuth Kit MMSTAT", "mmstat", "Forensics", [
    ("Volume system type", 'mmstat "{disk_image}"', "Identify the image volume system."),
])

add_profile("Kali - Sleuth Kit ILS", "ils", "Forensics", [
    ("Inode inventory", 'ils "{filesystem_image}"', "Display inode metadata."),
])

add_profile("Kali - EWFInfo", "ewfinfo", "Forensics", [
    ("Evidence image information", 'ewfinfo "{image}"', "Inspect EWF evidence image metadata."),
])

add_profile("Kali - EWFVerify", "ewfverify", "Forensics", [
    ("Verify evidence image", 'ewfverify "{image}"', "Verify EWF evidence integrity."),
])

add_profile("Kali - PDFInfo", "pdfinfo", "Forensics", [
    ("PDF metadata", 'pdfinfo "{file}"', "Display PDF document metadata."),
    ("PDF metadata stream", 'pdfinfo -meta "{file}"', "Display embedded metadata."),
])

add_profile("Kali - PDFImages", "pdfimages", "Forensics", [
    ("Embedded image inventory", 'pdfimages -list "{file}"', "Display images contained in a PDF."),
])

add_profile("Kali - PDFFonts", "pdffonts", "Forensics", [
    ("Embedded font inventory", 'pdffonts "{file}"', "Display fonts contained in a PDF."),
])

add_profile("Kali - Xxd", "xxd", "Forensics", [
    ("Hexadecimal view", 'xxd "{file}"', "Display hexadecimal file content."),
    ("File header", 'xxd -l 512 "{file}"', "Inspect the first 512 bytes."),
    ("Binary representation", 'xxd -b -l 128 "{file}"', "Inspect the first 128 bytes in binary."),
])

add_profile("Kali - B2Sum", "b2sum", "Cryptography", [
    ("BLAKE2 checksum", 'b2sum "{file}"', "Calculate a BLAKE2 checksum."),
    ("Verify manifest", 'b2sum -c "{manifest}"', "Verify an existing checksum manifest."),
])


# ==================================================
# BINARY AND DEVELOPMENT ANALYSIS
# ==================================================

add_profile("Development - NM", "nm", "Development", [
    ("Binary symbols", 'nm "{binary}"', "Display binary symbols."),
    ("Demangled symbols", 'nm -C "{binary}"', "Display readable C++ symbols."),
    ("Dynamic symbols", 'nm -D "{binary}"', "Display dynamic symbols."),
])

add_profile("Development - Size", "size", "Development", [
    ("Binary section sizes", 'size "{binary}"', "Display binary section sizes."),
    ("Detailed sections", 'size -A "{binary}"', "Display detailed section sizes."),
])

add_profile("Development - Addr2line", "addr2line", "Development", [
    ("Address to source", 'addr2line -e "{binary}" -f -C "{address}"', "Resolve a binary address to source information."),
])

add_profile("Development - C++Filt", "c++filt", "Development", [
    ("Demangle symbol", 'c++filt "{symbol}"', "Convert a mangled C++ symbol to readable form."),
])

add_profile("Development - Checksec", "checksec", "Development", [
    ("Binary hardening", 'checksec --file="{binary}"', "Inspect binary security protections."),
])

add_profile("Development - Radare2", "r2", "Development", [
    ("Read-only binary analysis", 'r2 -q -c iI "{binary}"', "Inspect binary information."),
    ("Binary sections", 'r2 -q -c iS "{binary}"', "Display binary sections."),
    ("Binary symbols", 'r2 -q -c is "{binary}"', "Display binary symbols."),
])

add_profile("Development - Rabin2", "rabin2", "Development", [
    ("Binary information", 'rabin2 -I "{binary}"', "Inspect executable metadata."),
    ("Binary imports", 'rabin2 -i "{binary}"', "Display imported symbols."),
    ("Binary sections", 'rabin2 -S "{binary}"', "Display binary sections."),
    ("Binary strings", 'rabin2 -z "{binary}"', "Display embedded strings."),
])

add_profile("Development - GDB", "gdb", "Development", [
    ("Binary file information", 'gdb -nx -nh -batch -ex "info files" "{binary}"', "Inspect a binary without running it."),
    ("GDB version", "gdb --version", "Display debugger version."),
])

add_profile("Development - ShellCheck", "shellcheck", "Development", [
    ("Shell script analysis", 'shellcheck "{script}"', "Check a shell script for errors."),
    ("JSON analysis", 'shellcheck -f json "{script}"', "Display structured script findings."),
])

add_profile("Development - Pylint", "pylint", "Development", [
    ("Python static analysis", 'pylint "{file}"', "Analyze local Python source."),
    ("Python errors only", 'pylint --errors-only "{file}"', "Display Python errors."),
])

add_profile("Development - Flake8", "flake8", "Development", [
    ("Python code inspection", 'flake8 "{file}"', "Check Python source formatting and errors."),
    ("Project statistics", 'flake8 --statistics "{directory}"', "Display project lint statistics."),
])

add_profile("Development - JQ", "jq", "Development", [
    ("Format JSON", 'jq . "{file}"', "Display formatted JSON."),
    ("JSON keys", 'jq keys "{file}"', "Display top-level JSON keys."),
    ("JSON type", 'jq type "{file}"', "Display the top-level JSON type."),
])


# ==================================================
# FILES AND RECOVERY
# ==================================================

add_profile("Files - 7Zip", "7z", "Files", [
    ("Archive contents", '7z l "{archive}"', "Display archive contents."),
    ("Verify archive", '7z t "{archive}"', "Test archive integrity."),
])

add_profile("Files - Gzip", "gzip", "Files", [
    ("Verify compressed file", 'gzip -t "{file}"', "Test gzip integrity."),
    ("Compressed file information", 'gzip -l "{file}"', "Display compression information."),
])

add_profile("Files - XZ", "xz", "Files", [
    ("Verify compressed file", 'xz -t "{file}"', "Test XZ integrity."),
    ("Compressed file information", 'xz -l "{file}"', "Display XZ metadata."),
])

add_profile("Files - Zstandard", "zstd", "Files", [
    ("Verify compressed file", 'zstd -t "{file}"', "Test Zstandard integrity."),
    ("Compressed file information", 'zstd -l "{file}"', "Display compression metadata."),
])

add_profile("Files - Diff", "diff", "Files", [
    ("Compare files", 'diff -u "{first_file}" "{second_file}"', "Display differences between files."),
    ("Compare directories", 'diff -qr "{first_directory}" "{second_directory}"', "Compare directory contents."),
])

add_profile("Files - CMP", "cmp", "Files", [
    ("Compare binary files", 'cmp "{first_file}" "{second_file}"', "Compare two files byte by byte."),
])

add_profile("Files - WC", "wc", "Files", [
    ("Text statistics", 'wc "{file}"', "Count lines, words and bytes."),
    ("Line count", 'wc -l "{file}"', "Count text lines."),
])

add_profile("Files - Head", "head", "Files", [
    ("First 50 lines", 'head -n 50 "{file}"', "Display the beginning of a file."),
])

add_profile("Files - Tail", "tail", "Files", [
    ("Last 100 lines", 'tail -n 100 "{file}"', "Display recent file contents."),
    ("Follow local log", 'tail -n 50 -f "{file}"', "Monitor a local log file until stopped."),
])

add_profile("Recovery - Dumpe2fs", "dumpe2fs", "Recovery", [
    ("EXT filesystem header", 'dumpe2fs -h "{filesystem_image}"', "Inspect EXT filesystem metadata."),
])

add_profile("Recovery - Tune2fs", "tune2fs", "Recovery", [
    ("EXT filesystem settings", 'tune2fs -l "{filesystem_image}"', "List filesystem settings without changing them."),
])

add_profile("Recovery - Debugfs", "debugfs", "Recovery", [
    ("Filesystem statistics", 'debugfs -R stats "{filesystem_image}"', "Inspect EXT filesystem statistics in read-only mode."),
    ("Root directory", 'debugfs -R "ls -l /" "{filesystem_image}"', "Inspect the root directory of an EXT image."),
])

add_profile("Recovery - FDisk", "fdisk", "Recovery", [
    ("Partition inventory", "fdisk -l", "Display available partition tables."),
    ("Image partitions", 'fdisk -l "{disk_image}"', "Inspect a disk image partition table."),
])


# ==================================================
# VALIDATE AND EXPORT
# ==================================================

def export_library():

    profiles.sort(
        key=lambda p: p["name"].casefold()
    )

    command_count = sum(
        len(p["commands"])
        for p in profiles
    )

    assert 0 < len(profiles) <= MAX_PROFILES
    assert 0 < command_count <= MAX_COMMANDS

    base_names = {
        p["name"].casefold()
        for p in base["profiles"]
    }

    new_names = set()

    for profile in profiles:

        name = profile["name"].casefold()

        assert name not in base_names
        assert name not in new_names

        new_names.add(name)

        assert len(profile["name"]) <= 100

        command_names = set()

        for command in profile["commands"]:

            title = command["name"].casefold()

            assert title not in command_names
            command_names.add(title)

            assert len(command["name"]) <= 100
            assert 0 < len(command["command"]) <= 32768

            assert command["variables"] == list(
                dict.fromkeys(
                    VARIABLE_PATTERN.findall(
                        command["command"]
                    )
                )
            )

            assert re.fullmatch(
                r"#[0-9a-fA-F]{6}",
                command["appearance"]["color"]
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

    encoded = (
        json.dumps(
            payload,
            indent=2,
            ensure_ascii=False
        ) + "\n"
    ).encode("utf-8")

    assert len(encoded) <= MAX_FILE_SIZE

    temporary = OUTPUT.with_suffix(".json.tmp")

    temporary.write_bytes(encoded)

    assert json.loads(
        temporary.read_text(encoding="utf-8")
    ) == payload

    temporary.replace(OUTPUT)

    print()
    print("=" * 58)
    print(" BLUECORE ARCHON - KALI TOOL LIBRARY V2")
    print("=" * 58)
    print(f"New profiles: {len(profiles)}")
    print(f"New commands: {command_count}")
    print(f"Unavailable tools: {len(skipped)}")
    print(f"File size: {len(encoded):,} bytes")
    print()

    for profile in profiles:
        print(
            f'{profile["name"]:<42}'
            f'{len(profile["commands"]):>3} commands'
        )

    if skipped:
        print("\nSkipped unavailable tools:")

        for name in skipped:
            print(f" - {name}")

    print()
    print("=" * 58)
    print(" COMBINED LIBRARY TOTALS")
    print("=" * 58)
    print(f'V1 profiles: {base["profile_count"]}')
    print(f'V1 commands: {base["command_count"]}')
    print(f"V2 profiles: {len(profiles)}")
    print(f"V2 commands: {command_count}")
    print(f'Total profiles: {base["profile_count"] + len(profiles)}')
    print(f'Total commands: {base["command_count"] + command_count}')
    print()
    print(f"Output: {OUTPUT}")
    print("Duplicate V1 profiles: NONE")
    print("JSON validation: PASSED")
    print("Original library: PRESERVED")
    print("Archon application: UNCHANGED")
    print("No commands executed.")
    print("=" * 58)


if __name__ == "__main__":
    export_library()
