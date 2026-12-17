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

PREVIOUS_LIBRARIES = [
    ROOT / "BlueCore_Archon_Kali_Library.json",
    ROOT / "BlueCore_Archon_Kali_Library_V2.json",
]

OUTPUT = ROOT / "BlueCore_Archon_Kali_Library_V3.json"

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

profiles = []
skipped = []
existing_names = set()

previous_profiles = 0
previous_commands = 0

for path in PREVIOUS_LIBRARIES:

    library = json.loads(
        path.read_text(encoding="utf-8")
    )

    assert library["format"] == "bluecore-archon"
    assert library["schema_version"] == SCHEMA_VERSION

    for profile in library["profiles"]:

        name = profile["name"].casefold()

        assert name not in existing_names

        existing_names.add(name)

        previous_profiles += 1
        previous_commands += len(profile["commands"])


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
    command_names = set()

    for title, command, description in commands:

        arguments = shlex.split(command)

        assert arguments
        assert arguments[0] == executable
        assert title.casefold() not in command_names

        command_names.add(title.casefold())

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
# SYSTEM ADMINISTRATION
# ==================================================

add_profile("System - ID", "id", "System", [
    ("Current identity", "id", "Display current user and group identifiers."),
    ("User identity", 'id "{username}"', "Display identifiers for a specified account."),
    ("Group names", "id -Gn", "Display current group memberships."),
])

add_profile("System - Groups", "groups", "System", [
    ("Current groups", "groups", "Display current group memberships."),
    ("Account groups", 'groups "{username}"', "Display group memberships for an account."),
])

add_profile("System - W", "w", "System", [
    ("Active sessions", "w", "Display active users and session activity."),
    ("Short session listing", "w -s", "Display compact session information."),
])

add_profile("System - Pgrep", "pgrep", "System", [
    ("Find process", 'pgrep -a -- "{process_name}"', "Find matching local processes."),
    ("Count processes", 'pgrep -c -- "{process_name}"', "Count matching local processes."),
])

add_profile("System - Dmesg", "dmesg", "System", [
    ("Kernel messages", "dmesg --color=never", "Display kernel messages when permitted."),
    ("Kernel warnings", "dmesg --level=warn,err,crit,alert,emerg --color=never", "Display kernel warnings and errors."),
])

add_profile("System - Locale", "locale", "System", [
    ("Current locale", "locale", "Display current language configuration."),
    ("Installed locales", "locale -a", "Display installed locales."),
])

add_profile("System - Printenv", "printenv", "System", [
    ("Home directory", "printenv HOME", "Display the configured home directory."),
    ("Desktop environment", "printenv XDG_CURRENT_DESKTOP", "Display desktop environment."),
    ("Executable search path", "printenv PATH", "Display executable search directories."),
])

add_profile("System - Getconf", "getconf", "System", [
    ("System configuration", "getconf -a", "Display system configuration limits."),
    ("Page size", "getconf PAGESIZE", "Display memory page size."),
    ("Word size", "getconf LONG_BIT", "Display system word size."),
])

add_profile("System - Nproc", "nproc", "System", [
    ("Available processors", "nproc", "Count available logical processors."),
    ("Installed processors", "nproc --all", "Count installed logical processors."),
])

add_profile("System - Dpkg Query", "dpkg-query", "System", [
    ("Package inventory", "dpkg-query -W", "Display installed packages and versions."),
    ("Package details", 'dpkg-query -s "{package}"', "Inspect package status."),
    ("Package ownership", 'dpkg-query -S "{file}"', "Identify the package owning a file."),
])

add_profile("System - APT Mark", "apt-mark", "System", [
    ("Manual packages", "apt-mark showmanual", "Display manually installed packages."),
    ("Automatic packages", "apt-mark showauto", "Display automatically installed packages."),
    ("Held packages", "apt-mark showhold", "Display packages held at their current versions."),
])

add_profile("System - Update Alternatives", "update-alternatives", "System", [
    ("Available alternatives", "update-alternatives --get-selections", "Display configured executable alternatives."),
    ("Alternative details", 'update-alternatives --display "{name}"', "Inspect an alternative configuration."),
])


# ==================================================
# HARDWARE AND DESKTOP
# ==================================================

add_profile("Hardware - ACPI", "acpi", "Hardware", [
    ("Battery information", "acpi -b", "Display battery status."),
    ("Thermal information", "acpi -t", "Display available thermal readings."),
    ("Power information", "acpi -V", "Display available ACPI information."),
])

add_profile("Hardware - Udevadm", "udevadm", "Hardware", [
    ("Device properties", 'udevadm info --query=property --name="{device}"', "Inspect local device properties."),
    ("Device database", "udevadm info --export-db", "Display the local device database."),
    ("Version", "udevadm --version", "Display installed version."),
])

add_profile("Hardware - LSMod", "lsmod", "Hardware", [
    ("Kernel modules", "lsmod", "Display loaded kernel modules."),
])

add_profile("Hardware - Modinfo", "modinfo", "Hardware", [
    ("Module information", 'modinfo "{module}"', "Inspect kernel module metadata."),
    ("Module filename", 'modinfo -F filename "{module}"', "Display module file location."),
    ("Module dependencies", 'modinfo -F depends "{module}"', "Display module dependencies."),
])

add_profile("Hardware - XInput", "xinput", "Hardware", [
    ("Input devices", "xinput list", "Display connected input devices."),
    ("Device properties", 'xinput list-props "{device}"', "Inspect input device properties."),
])

add_profile("Hardware - XDPYInfo", "xdpyinfo", "Hardware", [
    ("Display information", "xdpyinfo", "Display X11 server information."),
    ("Display extensions", "xdpyinfo -queryExtensions", "Display supported X11 extensions."),
])

add_profile("Hardware - V4L2", "v4l2-ctl", "Hardware", [
    ("Video devices", "v4l2-ctl --list-devices", "Display local video devices."),
    ("Device capabilities", 'v4l2-ctl -d "{device}" --all', "Inspect video device capabilities."),
    ("Supported formats", 'v4l2-ctl -d "{device}" --list-formats-ext', "Display supported video formats."),
])

add_profile("Hardware - Bluetoothctl", "bluetoothctl", "Hardware", [
    ("Bluetooth controllers", "bluetoothctl list", "Display local Bluetooth controllers."),
    ("Controller status", "bluetoothctl show", "Inspect local Bluetooth controller status."),
])

add_profile("Hardware - ALSA Playback", "aplay", "Hardware", [
    ("Playback hardware", "aplay -l", "Display audio playback hardware."),
    ("Playback devices", "aplay -L", "Display configured playback devices."),
])

add_profile("Hardware - ALSA Recording", "arecord", "Hardware", [
    ("Recording hardware", "arecord -l", "Display audio input hardware."),
    ("Recording devices", "arecord -L", "Display configured audio input devices."),
])

add_profile("Hardware - PulseAudio", "pactl", "Hardware", [
    ("Audio server information", "pactl info", "Display audio server configuration."),
    ("Audio outputs", "pactl list short sinks", "Display available audio outputs."),
    ("Audio inputs", "pactl list short sources", "Display available audio inputs."),
])


# ==================================================
# LOCAL NETWORK MONITORING
# ==================================================

add_profile("Network - IFConfig", "ifconfig", "Network", [
    ("Interface inventory", "ifconfig -a", "Display local network interfaces."),
    ("Interface information", 'ifconfig "{interface}"', "Inspect a local interface."),
])

add_profile("Network - Route", "route", "Network", [
    ("IPv4 routing table", "route -n", "Display local IPv4 routes."),
    ("IPv6 routing table", "route -A inet6 -n", "Display local IPv6 routes."),
])

add_profile("Network - VNStat", "vnstat", "Network", [
    ("Traffic overview", "vnstat", "Display recorded local traffic statistics."),
    ("Daily statistics", "vnstat -d", "Display daily traffic totals."),
    ("Monthly statistics", "vnstat -m", "Display monthly traffic totals."),
    ("Hourly statistics", "vnstat -h", "Display hourly traffic totals."),
])

add_profile("Network - IWConfig", "iwconfig", "Network", [
    ("Wireless configuration", "iwconfig", "Display local wireless configuration."),
    ("Interface details", 'iwconfig "{interface}"', "Inspect wireless interface properties."),
])

add_profile("Network - IP Monitor", "ip", "Network", [
    ("Monitor interface changes", "ip monitor link", "Monitor local interface changes until stopped."),
    ("Monitor address changes", "ip monitor address", "Monitor local address changes until stopped."),
    ("Monitor routing changes", "ip monitor route", "Monitor local routing changes until stopped."),
])

add_profile("Network - Hostname", "hostname", "Network", [
    ("Local hostname", "hostname", "Display local hostname."),
    ("Local addresses", "hostname -I", "Display assigned local IP addresses."),
])


# ==================================================
# DEFENSIVE SOFTWARE ANALYSIS
# ==================================================

add_profile("Defensive - Bandit", "bandit", "Defensive", [
    ("Analyze Python file", 'bandit "{file}"', "Review Python source for insecure coding patterns."),
    ("Analyze Python project", 'bandit -r "{directory}"', "Review a local Python project."),
    ("JSON findings", 'bandit -r "{directory}" -f json', "Display structured security findings."),
])

add_profile("Defensive - Pip Audit", "pip-audit", "Defensive", [
    ("Audit Python dependencies", "pip-audit", "Check installed dependencies against vulnerability records."),
    ("Audit requirements", 'pip-audit -r "{requirements_file}"', "Review dependencies listed in a requirements file."),
])

add_profile("Defensive - YARA", "yara", "Defensive", [
    ("Inspect local sample", 'yara "{rules_file}" "{sample_file}"', "Match a local sample against existing detection rules."),
    ("Inspect sample directory", 'yara -r "{rules_file}" "{directory}"', "Check local samples against existing detection rules."),
    ("Version", "yara --version", "Display installed version."),
])

add_profile("Defensive - ClamAV Configuration", "clamconf", "Defensive", [
    ("Configuration overview", "clamconf", "Display local antivirus configuration."),
    ("Non-default settings", "clamconf -n", "Display non-default antivirus settings."),
])

add_profile("Defensive - AppArmor Enabled", "aa-enabled", "Defensive", [
    ("Check AppArmor", "aa-enabled", "Check whether AppArmor is enabled."),
])

add_profile("Defensive - SSH Key Information", "ssh-keygen", "Defensive", [
    ("Public key fingerprint", 'ssh-keygen -lf "{public_key_file}"', "Display a public key fingerprint."),
    ("Certificate information", 'ssh-keygen -Lf "{certificate_file}"', "Inspect an SSH certificate."),
])


# ==================================================
# DIGITAL FORENSICS AND DOCUMENTS
# ==================================================

add_profile("Kali - Sleuth Kit FSCheck", "fscheck", "Forensics", [
    ("Filesystem consistency", 'fscheck "{filesystem_image}"', "Inspect supported filesystem image consistency."),
])

add_profile("Kali - Sleuth Kit FFInd", "ffind", "Forensics", [
    ("Find inode filename", 'ffind "{filesystem_image}" "{inode}"', "Identify filenames associated with an inode."),
])

add_profile("Kali - Sleuth Kit BLKStat", "blkstat", "Forensics", [
    ("Block information", 'blkstat "{filesystem_image}" "{block}"', "Inspect filesystem block metadata."),
])

add_profile("Kali - Sleuth Kit BLKCat", "blkcat", "Forensics", [
    ("Block hexadecimal content", 'blkcat -h "{filesystem_image}" "{block}"', "Inspect local image block content."),
])

add_profile("Kali - QPDF", "qpdf", "Forensics", [
    ("Check PDF integrity", 'qpdf --check "{file}"', "Check PDF document structure."),
    ("Page inventory", 'qpdf --show-pages "{file}"', "Inspect PDF page objects."),
    ("Cross-reference table", 'qpdf --show-xref "{file}"', "Inspect PDF cross-reference records."),
])

add_profile("Kali - PDFToText", "pdftotext", "Forensics", [
    ("Display document text", 'pdftotext "{file}" -', "Display extracted PDF text."),
    ("Preserve document layout", 'pdftotext -layout "{file}" -', "Display PDF text with approximate layout."),
])

add_profile("Kali - SQLite", "sqlite3", "Forensics", [
    ("Database tables", 'sqlite3 -readonly "{database}" ".tables"', "Display tables in a local database."),
    ("Database schema", 'sqlite3 -readonly "{database}" ".schema"', "Inspect local database structure."),
    ("Integrity check", 'sqlite3 -readonly "{database}" "PRAGMA integrity_check;"', "Verify database consistency."),
    ("Database information", 'sqlite3 -readonly "{database}" ".dbinfo"', "Display local database metadata."),
])

add_profile("Kali - OLEID", "oleid", "Forensics", [
    ("Document indicators", 'oleid "{file}"', "Inspect indicators in an Office document."),
])

add_profile("Kali - OLEVBA", "olevba", "Forensics", [
    ("Macro analysis", 'olevba -a "{file}"', "Analyze embedded Office macros without executing them."),
])

add_profile("Kali - OLEMeta", "olemeta", "Forensics", [
    ("Office metadata", 'olemeta "{file}"', "Inspect OLE document metadata."),
])

add_profile("Kali - OLEDir", "oledir", "Forensics", [
    ("OLE directory entries", 'oledir "{file}"', "Inspect OLE document directory structure."),
])

add_profile("Kali - PNGCheck", "pngcheck", "Forensics", [
    ("Verify PNG", 'pngcheck "{file}"', "Check PNG structure and integrity."),
    ("Detailed PNG inspection", 'pngcheck -v "{file}"', "Inspect PNG chunks and metadata."),
])

add_profile("Kali - JPEGInfo", "jpeginfo", "Forensics", [
    ("JPEG integrity", 'jpeginfo -c "{file}"', "Check JPEG file integrity."),
])

add_profile("Kali - TIFFInfo", "tiffinfo", "Forensics", [
    ("TIFF metadata", 'tiffinfo "{file}"', "Display TIFF image information."),
])

add_profile("Kali - LZ4", "lz4", "Files", [
    ("Verify compressed file", 'lz4 -t "{file}"', "Check LZ4 compressed file integrity."),
    ("Compressed file information", 'lz4 -l "{file}"', "Display compressed file metadata."),
])


# ==================================================
# CRYPTOGRAPHY
# ==================================================

add_profile("Cryptography - GPG", "gpg", "Cryptography", [
    ("Public key inventory", "gpg --list-keys", "Display available public keys."),
    ("Public key fingerprints", "gpg --fingerprint", "Display public key fingerprints."),
    ("Inspect public key file", 'gpg --show-keys "{key_file}"', "Inspect a key file without importing it."),
    ("Verify signature", 'gpg --verify "{signature_file}" "{data_file}"', "Verify a detached digital signature."),
])

add_profile("Cryptography - Base64", "base64", "Cryptography", [
    ("Encode local file", 'base64 "{file}"', "Display Base64 encoded file content."),
    ("Decode local file", 'base64 -d "{file}"', "Decode Base64 content to standard output."),
])

add_profile("Cryptography - Base32", "base32", "Cryptography", [
    ("Encode local file", 'base32 "{file}"', "Display Base32 encoded file content."),
    ("Decode local file", 'base32 -d "{file}"', "Decode Base32 content to standard output."),
])

add_profile("Cryptography - SHA-224", "sha224sum", "Cryptography", [
    ("Calculate checksum", 'sha224sum "{file}"', "Calculate SHA-224 checksum."),
    ("Verify manifest", 'sha224sum -c "{manifest}"', "Verify an existing checksum manifest."),
])

add_profile("Cryptography - SHA-384", "sha384sum", "Cryptography", [
    ("Calculate checksum", 'sha384sum "{file}"', "Calculate SHA-384 checksum."),
    ("Verify manifest", 'sha384sum -c "{manifest}"', "Verify an existing checksum manifest."),
])

add_profile("Cryptography - Cksum", "cksum", "Cryptography", [
    ("File checksum", 'cksum "{file}"', "Calculate a CRC checksum."),
])


# ==================================================
# DEVELOPMENT AND STATIC ANALYSIS
# ==================================================

add_profile("Development - GCC", "gcc", "Development", [
    ("Compiler version", "gcc --version", "Display compiler version."),
    ("Check C syntax", 'gcc -fsyntax-only "{file}"', "Check C source without generating an executable."),
    ("Compiler configuration", "gcc -v", "Display compiler configuration."),
])

add_profile("Development - G++", "g++", "Development", [
    ("Compiler version", "g++ --version", "Display C++ compiler version."),
    ("Check C++ syntax", 'g++ -fsyntax-only "{file}"', "Check C++ source syntax."),
])

add_profile("Development - Clang", "clang", "Development", [
    ("Compiler version", "clang --version", "Display Clang version."),
    ("Check source syntax", 'clang -fsyntax-only "{file}"', "Check local source syntax."),
])

add_profile("Development - Cppcheck", "cppcheck", "Development", [
    ("Analyze source file", 'cppcheck "{file}"', "Analyze local C or C++ source."),
    ("Analyze project", 'cppcheck --enable=warning,style,performance,portability "{directory}"', "Inspect local source quality."),
])

add_profile("Development - LLVM Readobj", "llvm-readobj", "Development", [
    ("Object headers", 'llvm-readobj --file-headers "{binary}"', "Inspect object file headers."),
    ("Object sections", 'llvm-readobj --sections "{binary}"', "Inspect object file sections."),
    ("Object symbols", 'llvm-readobj --symbols "{binary}"', "Inspect object file symbols."),
])

add_profile("Development - AR", "ar", "Development", [
    ("Archive members", 'ar t "{archive}"', "Display static library archive members."),
    ("Detailed members", 'ar tv "{archive}"', "Display archive member details."),
])

add_profile("Development - Pkg Config", "pkg-config", "Development", [
    ("Available libraries", "pkg-config --list-all", "Display available development libraries."),
    ("Library version", 'pkg-config --modversion "{package}"', "Display development library version."),
    ("Compiler flags", 'pkg-config --cflags "{package}"', "Display library compiler flags."),
    ("Linker flags", 'pkg-config --libs "{package}"', "Display library linker flags."),
])

add_profile("Development - Bash Syntax", "bash", "Development", [
    ("Check script syntax", 'bash -n "{script}"', "Check shell script syntax without executing it."),
    ("Bash version", "bash --version", "Display Bash version."),
])

add_profile("Development - XML Lint", "xmllint", "Development", [
    ("Validate XML", 'xmllint --nonet --noout "{file}"', "Check XML syntax without network access."),
    ("Format XML", 'xmllint --nonet --format "{file}"', "Display formatted XML."),
])

add_profile("Development - JSON Tool", "json_pp", "Development", [
    ("Version", "json_pp -V", "Display JSON processor version."),
])

add_profile("Development - Java", "java", "Development", [
    ("Java version", "java -version", "Display Java runtime version."),
    ("Runtime settings", "java -XshowSettings:properties -version", "Display Java runtime properties."),
])

add_profile("Development - Javap", "javap", "Development", [
    ("Class information", 'javap "{class_file}"', "Inspect compiled Java class information."),
    ("Bytecode inspection", 'javap -c "{class_file}"', "Display Java bytecode."),
    ("Detailed class metadata", 'javap -verbose "{class_file}"', "Inspect Java class metadata."),
])


# ==================================================
# FILE UTILITIES
# ==================================================

add_profile("Files - Realpath", "realpath", "Files", [
    ("Resolve path", 'realpath -- "{path}"', "Display canonical filesystem path."),
])

add_profile("Files - Readlink", "readlink", "Files", [
    ("Symbolic link target", 'readlink -- "{path}"', "Display symbolic link target."),
    ("Canonical target", 'readlink -f -- "{path}"', "Resolve symbolic links."),
])

add_profile("Files - Namei", "namei", "Files", [
    ("Path components", 'namei -l "{path}"', "Inspect permissions along a filesystem path."),
])

add_profile("Files - Sort", "sort", "Files", [
    ("Sort text", 'sort -- "{file}"', "Display sorted text."),
    ("Unique sorted lines", 'sort -u -- "{file}"', "Display unique sorted lines."),
    ("Numeric sorting", 'sort -n -- "{file}"', "Display numerically sorted text."),
])

add_profile("Files - Uniq", "uniq", "Files", [
    ("Adjacent unique lines", 'uniq -- "{file}"', "Remove adjacent duplicate lines from output."),
    ("Adjacent line counts", 'uniq -c -- "{file}"', "Count adjacent repeated lines."),
])

add_profile("Files - Cut", "cut", "Files", [
    ("Extract CSV field", 'cut -d , -f "{field_number}" -- "{file}"', "Extract a delimiter-separated field."),
    ("Extract character range", 'cut -c "{range}" -- "{file}"', "Display a character range from each line."),
])

add_profile("Files - NL", "nl", "Files", [
    ("Number text lines", 'nl -ba -- "{file}"', "Display numbered text lines."),
])

add_profile("Files - Fold", "fold", "Files", [
    ("Wrap text", 'fold -s -w "{width}" -- "{file}"', "Display text wrapped to a selected width."),
])

add_profile("Files - Bzip2", "bzip2", "Files", [
    ("Verify compressed file", 'bzip2 -t "{file}"', "Verify Bzip2 file integrity."),
    ("Display decompressed content", 'bzip2 -dc "{file}"', "Display decompressed content without changing the original."),
])

add_profile("Files - Zcat", "zcat", "Files", [
    ("Read compressed log", 'zcat -- "{file}"', "Display gzip-compressed file content."),
])


# ==================================================
# RECOVERY AND STORAGE INSPECTION
# ==================================================

add_profile("Recovery - Parted", "parted", "Recovery", [
    ("Partition inventory", "parted -l", "Display available partition layouts."),
])

add_profile("Recovery - SFDisk", "sfdisk", "Recovery", [
    ("Partition inventory", "sfdisk --list", "Display partition information."),
    ("Image partition table", 'sfdisk --dump "{disk_image}"', "Display a disk image partition table."),
])

add_profile("Recovery - Wipefs Inspection", "wipefs", "Recovery", [
    ("Inspect filesystem signatures", 'wipefs --no-act "{device}"', "Display signatures without erasing them."),
])

add_profile("Recovery - EXT Consistency", "e2fsck", "Recovery", [
    ("Read-only image check", 'e2fsck -fn "{filesystem_image}"', "Check an unmounted EXT image without repairs."),
])

add_profile("Recovery - FAT Consistency", "fsck.fat", "Recovery", [
    ("Read-only FAT check", 'fsck.fat -n "{filesystem_image}"', "Check an unmounted FAT image without repairs."),
])

add_profile("Recovery - XFS Information", "xfs_info", "Recovery", [
    ("Filesystem information", 'xfs_info "{filesystem_path}"', "Display XFS filesystem geometry."),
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

    for profile in profiles:

        assert 0 < len(profile["name"]) <= 100

        for command in profile["commands"]:

            assert 0 < len(command["name"]) <= 100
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
    print(" BLUECORE ARCHON - KALI TOOL LIBRARY V3")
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
    print(f"Previous profiles: {previous_profiles}")
    print(f"Previous commands: {previous_commands}")
    print(f"V3 profiles: {len(profiles)}")
    print(f"V3 commands: {command_count}")
    print(f"Total profiles: {previous_profiles + len(profiles)}")
    print(f"Total commands: {previous_commands + command_count}")
    print()
    print(f"Output: {OUTPUT}")
    print("Duplicate profile names: NONE")
    print("JSON validation: PASSED")
    print("Previous libraries: PRESERVED")
    print("Archon application: UNCHANGED")
    print("No commands executed.")
    print("=" * 58)


if __name__ == "__main__":
    export_library()
