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
    *[
        ROOT / f"BlueCore_Archon_Kali_Library_V{v}.json"
        for v in range(2, 6)
    ],
]

OUTPUT = ROOT / "BlueCore_Archon_Kali_Library_V6.json"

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
    "Containers": "#245b80",
    "Applications": "#534978",
    "Backup": "#486b42",
    "Electronics": "#356b72",
    "Performance": "#65552f",
}

VARIABLE_PATTERN = re.compile(
    r"\{([A-Za-z_][A-Za-z0-9_]*)\}"
)

profiles = []
skipped = []
existing_names = set()
existing_commands = set()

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

        for command in profile["commands"]:
            existing_commands.add(
                tuple(shlex.split(command["command"]))
            )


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

        if tuple(arguments) in existing_commands:
            continue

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

        existing_commands.add(tuple(arguments))

    if not records:
        return

    profiles.append({
        "name": name,
        "commands": records
    })

    existing_names.add(name.casefold())


# ==================================================
# SYSTEM PERFORMANCE
# ==================================================

add_profile("Performance - Perf", "perf", "Performance", [
    ("Available performance events", "perf list", "Display supported performance counters."),
    ("Version", "perf --version", "Display installed performance tool version."),
    ("System measurement", "perf stat -a sleep 5", "Collect five seconds of system performance counters when permitted."),
])

add_profile("Performance - DStat", "dstat", "Performance", [
    ("System statistics", "dstat 1 10", "Collect ten system performance measurements."),
    ("CPU and memory", "dstat -cm 1 10", "Monitor processor and memory usage."),
    ("Disk and network", "dstat -dn 1 10", "Monitor disk and network utilization."),
])

add_profile("Performance - Atop", "atop", "Performance", [
    ("System monitor", "atop", "Open interactive system monitoring in a native terminal."),
    ("System snapshot", "atop 1 2", "Collect two system activity snapshots."),
])

add_profile("Performance - Glances", "glances", "Performance", [
    ("System dashboard", "glances", "Open interactive system monitoring."),
    ("Version", "glances --version", "Display installed version."),
])

add_profile("Performance - BTop", "btop", "Performance", [
    ("Resource dashboard", "btop", "Open interactive resource monitoring."),
    ("Version", "btop --version", "Display installed version."),
])

add_profile("Performance - NMon", "nmon", "Performance", [
    ("Performance dashboard", "nmon", "Open interactive system performance monitoring."),
])

add_profile("Performance - Slabtop", "slabtop", "Performance", [
    ("Kernel memory snapshot", "slabtop -o", "Display kernel slab memory statistics."),
])

add_profile("Performance - PS Mem", "ps_mem", "Performance", [
    ("Application memory usage", "ps_mem", "Display estimated application memory usage."),
])

add_profile("Performance - Time", "time", "Performance", [
    ("Measure file checksum", 'time -v sha256sum "{file}"', "Measure resources used when calculating a file checksum."),
])

add_profile("Performance - Hyperfine", "hyperfine", "Performance", [
    ("Version", "hyperfine --version", "Display benchmark utility version."),
    ("Checksum benchmark", 'hyperfine --runs 3 "sha256sum /etc/os-release"', "Benchmark a fixed local checksum operation."),
])


# ==================================================
# NETWORK AND DNS DIAGNOSTICS
# ==================================================

add_profile("Network - Dig Local", "dig", "Network", [
    ("Localhost DNS lookup", "dig localhost A", "Resolve localhost using the configured DNS resolver."),
    ("Local resolver response", "dig localhost AAAA", "Inspect the IPv6 localhost DNS response."),
    ("Version", "dig -v", "Display installed DNS utility version."),
])

add_profile("Network - Host Local", "host", "Network", [
    ("Localhost lookup", "host localhost", "Inspect localhost name resolution."),
    ("Loopback reverse lookup", "host 127.0.0.1", "Inspect loopback reverse DNS resolution."),
])

add_profile("Network - NSLookup Local", "nslookup", "Network", [
    ("Localhost resolution", "nslookup localhost", "Check localhost name resolution."),
])

add_profile("Network - Getent Hosts", "getent", "Network", [
    ("Localhost records", "getent hosts localhost", "Inspect local name service records."),
    ("IPv4 localhost records", "getent ahostsv4 localhost", "Inspect IPv4 localhost resolution."),
    ("IPv6 localhost records", "getent ahostsv6 localhost", "Inspect IPv6 localhost resolution."),
])

add_profile("Network - IP Address Labels", "ip", "Network", [
    ("IPv6 address labels", "ip addrlabel list", "Display local IPv6 address selection labels."),
    ("Multicast addresses", "ip maddr show", "Display configured multicast memberships."),
    ("Network namespaces", "ip netns list", "Display named local network namespaces."),
])

add_profile("Network - SS Extended", "ss", "Network", [
    ("TCP socket details", "ss -tni", "Display local TCP connection statistics."),
    ("UDP socket details", "ss -uan", "Display local UDP sockets."),
    ("Socket memory", "ss -tmn", "Display TCP socket memory information."),
])

add_profile("Network - NMCLI Details", "nmcli", "Network", [
    ("Device configuration", 'nmcli device show "{interface}"', "Inspect local network interface configuration."),
    ("Wireless radio status", "nmcli radio all", "Display wireless radio state."),
    ("Network permissions", "nmcli general permissions", "Display NetworkManager permissions."),
])


# ==================================================
# ELECTRONICS AND EMBEDDED DEVELOPMENT
# ==================================================

add_profile("Electronics - Arduino CLI", "arduino-cli", "Electronics", [
    ("Connected boards", "arduino-cli board list", "Display detected Arduino boards."),
    ("Installed board cores", "arduino-cli core list", "Display installed board support packages."),
    ("Installed libraries", "arduino-cli lib list", "Display installed Arduino libraries."),
    ("Board details", 'arduino-cli board details -b "{fqbn}"', "Inspect a selected board definition."),
    ("Version", "arduino-cli version", "Display installed Arduino CLI version."),
])

add_profile("Electronics - PlatformIO", "pio", "Electronics", [
    ("Connected devices", "pio device list", "Display detected serial devices."),
    ("Installed platforms", "pio platform list", "Display installed embedded development platforms."),
    ("System information", "pio system info", "Display PlatformIO environment information."),
])

add_profile("Electronics - AVR GCC", "avr-gcc", "Electronics", [
    ("Compiler version", "avr-gcc --version", "Display AVR compiler version."),
    ("Compiler configuration", "avr-gcc -v", "Display AVR compiler configuration."),
    ("Check AVR source", 'avr-gcc -mmcu="{microcontroller}" -fsyntax-only "{file}"', "Check AVR C source syntax."),
])

add_profile("Electronics - AVR Size", "avr-size", "Electronics", [
    ("Firmware size", 'avr-size "{elf_file}"', "Display compiled AVR firmware section sizes."),
    ("Detailed firmware size", 'avr-size -A "{elf_file}"', "Inspect individual firmware sections."),
])

add_profile("Electronics - AVR Objdump", "avr-objdump", "Electronics", [
    ("Firmware sections", 'avr-objdump -h "{elf_file}"', "Display AVR firmware sections."),
    ("Firmware disassembly", 'avr-objdump -d "{elf_file}"', "Inspect compiled AVR instructions."),
])

add_profile("Electronics - ARM GCC", "arm-none-eabi-gcc", "Electronics", [
    ("Compiler version", "arm-none-eabi-gcc --version", "Display ARM embedded compiler version."),
    ("Compiler configuration", "arm-none-eabi-gcc -v", "Display ARM compiler configuration."),
])

add_profile("Electronics - ARM Size", "arm-none-eabi-size", "Electronics", [
    ("Firmware size", 'arm-none-eabi-size "{elf_file}"', "Display compiled ARM firmware size."),
    ("Section sizes", 'arm-none-eabi-size -A "{elf_file}"', "Display individual firmware section sizes."),
])

add_profile("Electronics - AVRDUDE", "avrdude", "Electronics", [
    ("Programmer documentation", "avrdude -?", "Display supported programmer options."),
])

add_profile("Electronics - OpenOCD", "openocd", "Electronics", [
    ("Version", "openocd --version", "Display installed debugger version."),
    ("Supported options", "openocd --help", "Display debugger configuration options."),
])

add_profile("Electronics - I2C Inventory", "i2cdetect", "Electronics", [
    ("Available I2C buses", "i2cdetect -l", "List local I2C adapters without probing attached devices."),
])

add_profile("Electronics - GPIO Inventory", "gpioinfo", "Electronics", [
    ("GPIO information", "gpioinfo", "Display local GPIO line information."),
])

add_profile("Electronics - GPIO Controllers", "gpiodetect", "Electronics", [
    ("GPIO controllers", "gpiodetect", "Display detected GPIO controllers."),
])

add_profile("Electronics - Sigrok", "sigrok-cli", "Electronics", [
    ("Supported hardware", "sigrok-cli --list-supported", "Display supported measurement hardware and formats."),
    ("Version", "sigrok-cli --version", "Display installed version."),
])

add_profile("Electronics - PulseView", "pulseview", "Electronics", [
    ("Launch logic analyzer", "pulseview", "Open the graphical signal analysis application."),
])

add_profile("Electronics - KiCad", "kicad", "Electronics", [
    ("Launch KiCad", "kicad", "Open the electronic circuit design environment."),
])

add_profile("Electronics - FreeCAD", "freecad", "Electronics", [
    ("Launch FreeCAD", "freecad", "Open the mechanical CAD environment."),
])

add_profile("Electronics - OpenSCAD", "openscad", "Electronics", [
    ("Launch OpenSCAD", "openscad", "Open the programmable CAD environment."),
    ("Version", "openscad --version", "Display installed version."),
])


# ==================================================
# DIGITAL FORENSICS
# ==================================================

add_profile("Kali - Sleuth Kit Sorter", "sorter", "Forensics", [
    ("Version", "sorter -V", "Display installed version."),
])

add_profile("Kali - SquashFS Inspection", "unsquashfs", "Forensics", [
    ("Filesystem metadata", 'unsquashfs -s "{image}"', "Inspect SquashFS filesystem metadata."),
    ("File inventory", 'unsquashfs -l "{image}"', "List files without extracting them."),
])

add_profile("Kali - CramFS Inspection", "fsck.cramfs", "Forensics", [
    ("Filesystem check", 'fsck.cramfs "{image}"', "Check a local CramFS image without extraction."),
])

add_profile("Kali - CPIO Inventory", "cpio", "Forensics", [
    ("Version", "cpio --version", "Display installed archive utility version."),
    ("Archive contents", 'cpio -it -F "{archive}"', "List CPIO archive entries."),
])

add_profile("Kali - BSDTar", "bsdtar", "Forensics", [
    ("Archive inventory", 'bsdtar -tf "{archive}"', "Display local archive contents."),
    ("Detailed archive inventory", 'bsdtar -tvf "{archive}"', "Display detailed archive entry information."),
])

add_profile("Kali - UnRAR", "unrar", "Forensics", [
    ("Archive inventory", 'unrar l "{archive}"', "Display RAR archive contents."),
    ("Archive integrity", 'unrar t "{archive}"', "Check RAR archive integrity."),
])

add_profile("Kali - Arj", "arj", "Forensics", [
    ("Archive inventory", 'arj l "{archive}"', "Display ARJ archive contents."),
    ("Archive integrity", 'arj t "{archive}"', "Check ARJ archive integrity."),
])

add_profile("Kali - Lhasa", "lha", "Forensics", [
    ("Archive inventory", 'lha l "{archive}"', "Display LHA archive contents."),
    ("Archive integrity", 'lha t "{archive}"', "Check LHA archive integrity."),
])

add_profile("Kali - GIF Information", "gifsicle", "Forensics", [
    ("GIF structure", 'gifsicle --info "{image}"', "Display GIF frame and image information."),
])

add_profile("Kali - WebAssembly Inspection", "wasm-objdump", "Forensics", [
    ("Module headers", 'wasm-objdump -h "{wasm_file}"', "Inspect WebAssembly module headers."),
    ("Module details", 'wasm-objdump -x "{wasm_file}"', "Display WebAssembly module metadata."),
    ("Disassembly", 'wasm-objdump -d "{wasm_file}"', "Inspect WebAssembly instructions."),
])

add_profile("Kali - WebAssembly Validation", "wasm-validate", "Forensics", [
    ("Validate module", 'wasm-validate "{wasm_file}"', "Validate a local WebAssembly module."),
])

add_profile("Kali - OLE Objects", "oleobj", "Forensics", [
    ("Version and options", "oleobj --help", "Display supported document inspection options."),
])

add_profile("Kali - DjVu Information", "djvudump", "Forensics", [
    ("Document structure", 'djvudump "{file}"', "Inspect DjVu document structure."),
])

add_profile("Kali - MuPDF Inspection", "mutool", "Forensics", [
    ("PDF information", 'mutool info "{file}"', "Inspect PDF document resources."),
    ("PDF trailer", 'mutool show "{file}" trailer', "Display PDF trailer information."),
    ("PDF pages", 'mutool show "{file}" pages', "Display PDF page object references."),
])


# ==================================================
# DEFENSIVE ANALYSIS
# ==================================================

add_profile("Defensive - YARA Compiler", "yarac", "Defensive", [
    ("Compile detection rules", 'yarac "{rules_file}" "{new_output_file}"', "Compile existing YARA detection rules into a new file."),
    ("Version", "yarac --version", "Display installed compiler version."),
])

add_profile("Defensive - Suricata Configuration", "suricata", "Defensive", [
    ("Configuration validation", 'suricata -T -c "{configuration_file}"', "Validate a local intrusion detection configuration."),
    ("Build information", "suricata --build-info", "Display supported detection engine features."),
    ("Version", "suricata -V", "Display installed version."),
])

add_profile("Defensive - Zeek", "zeek", "Defensive", [
    ("Version", "zeek --version", "Display installed network analysis engine version."),
    ("Supported options", "zeek --help", "Display network analysis configuration options."),
])

add_profile("Defensive - Snort Configuration", "snort", "Defensive", [
    ("Validate configuration", 'snort -T -c "{configuration_file}"', "Validate a local intrusion detection configuration."),
    ("Version", "snort -V", "Display installed version."),
])

add_profile("Defensive - Logrotate", "logrotate", "Defensive", [
    ("Preview log rotation", 'logrotate -d "{configuration_file}"', "Inspect log rotation behavior without rotating logs."),
    ("Version", "logrotate --version", "Display installed version."),
])

add_profile("Defensive - Visudo Validation", "visudo", "Defensive", [
    ("Check sudo configuration", "visudo -c", "Validate existing sudo configuration when permitted."),
])

add_profile("Defensive - PWCheck", "pwck", "Defensive", [
    ("Read-only account consistency", "pwck -r", "Check local account database consistency without changes."),
])

add_profile("Defensive - GRPCheck", "grpck", "Defensive", [
    ("Read-only group consistency", "grpck -r", "Check local group database consistency without changes."),
])

add_profile("Defensive - Systemd Verify", "systemd-analyze", "Defensive", [
    ("Validate service definition", 'systemd-analyze verify "{unit_file}"', "Check a local systemd unit definition."),
])

add_profile("Defensive - Systemd Tmpfiles", "systemd-tmpfiles", "Defensive", [
    ("Configuration inventory", "systemd-tmpfiles --cat-config", "Display configured temporary file policies."),
])

add_profile("Defensive - Systemd Sysusers", "systemd-sysusers", "Defensive", [
    ("Configuration inventory", "systemd-sysusers --cat-config", "Display configured system account policies."),
])

add_profile("Defensive - Sudo Version", "sudo", "Defensive", [
    ("Sudo version", "sudo -V", "Display installed privilege management version."),
])


# ==================================================
# CRYPTOGRAPHY AND CERTIFICATES
# ==================================================

add_profile("Cryptography - OpenSSL Public Keys", "openssl", "Cryptography", [
    ("Inspect public key", 'openssl pkey -pubin -in "{public_key}" -text -noout', "Inspect a local public key."),
    ("Certificate fingerprint", 'openssl x509 -in "{certificate}" -fingerprint -sha256 -noout', "Calculate a certificate fingerprint."),
    ("Certificate validity", 'openssl x509 -in "{certificate}" -dates -noout', "Display certificate validity dates."),
    ("Certificate identity", 'openssl x509 -in "{certificate}" -subject -issuer -noout', "Display certificate subject and issuer."),
    ("Verify certificate", 'openssl verify -CAfile "{ca_certificate}" "{certificate}"', "Verify a local certificate against a specified CA."),
])

add_profile("Cryptography - OpenSSL ASN1", "openssl", "Cryptography", [
    ("Inspect DER structure", 'openssl asn1parse -inform DER -in "{file}"', "Inspect ASN.1 encoded local data."),
    ("Inspect PEM structure", 'openssl asn1parse -inform PEM -in "{file}"', "Inspect PEM encoded ASN.1 data."),
])

add_profile("Cryptography - BLAKE3", "b3sum", "Cryptography", [
    ("Calculate checksum", 'b3sum "{file}"', "Calculate a BLAKE3 file checksum."),
    ("Verify manifest", 'b3sum --check "{manifest}"', "Verify an existing checksum manifest."),
])

add_profile("Cryptography - RHash", "rhash", "Cryptography", [
    ("SHA-256 checksum", 'rhash --sha256 "{file}"', "Calculate a SHA-256 file checksum."),
    ("SHA-512 checksum", 'rhash --sha512 "{file}"', "Calculate a SHA-512 file checksum."),
    ("Supported hashes", "rhash --list-hashes", "Display supported checksum algorithms."),
])

add_profile("Cryptography - Minisign", "minisign", "Cryptography", [
    ("Verify file signature", 'minisign -Vm "{file}" -p "{public_key}"', "Verify a local file signature."),
])

add_profile("Cryptography - Certtool", "certtool", "Cryptography", [
    ("Certificate information", 'certtool --certificate-info --infile "{certificate}"', "Inspect local certificate metadata."),
    ("Version", "certtool --version", "Display installed certificate utility version."),
])


# ==================================================
# FILE AND TEXT PROCESSING
# ==================================================

add_profile("Files - AWK", "awk", "Files", [
    ("Number of records", 'awk "END {{print NR}}" "{file}"'.replace("{{", "{").replace("}}", "}"), "Count input records."),
    ("First column", 'awk "{{print $1}}" "{file}"'.replace("{{", "{").replace("}}", "}"), "Display the first whitespace-separated column."),
])

add_profile("Files - Sed Preview", "sed", "Files", [
    ("First ten lines", 'sed -n "1,10p" "{file}"', "Display the first ten lines."),
    ("Remove blank lines from output", 'sed "/^$/d" "{file}"', "Display text without empty lines, leaving the original unchanged."),
])

add_profile("Files - Expand", "expand", "Files", [
    ("Expand tabs", 'expand -t 4 "{file}"', "Display text with tabs converted to spaces."),
])

add_profile("Files - Unexpand", "unexpand", "Files", [
    ("Convert spaces to tabs", 'unexpand -a -t 4 "{file}"', "Display converted text without modifying the source."),
])

add_profile("Files - TAC", "tac", "Files", [
    ("Reverse line order", 'tac "{file}"', "Display lines in reverse order."),
])

add_profile("Files - REV", "rev", "Files", [
    ("Reverse characters", 'rev "{file}"', "Reverse characters within each output line."),
])

add_profile("Files - Iconv", "iconv", "Files", [
    ("Supported encodings", "iconv -l", "Display supported text encodings."),
    ("Convert to UTF-8", 'iconv -f "{source_encoding}" -t UTF-8 "{file}"', "Display converted UTF-8 text."),
])

add_profile("Files - Enca", "enca", "Files", [
    ("Detect text encoding", 'enca "{file}"', "Estimate the encoding of a local text file."),
])

add_profile("Files - Column", "column", "Files", [
    ("Format text columns", 'column -t "{file}"', "Display aligned whitespace-separated columns."),
    ("Format CSV columns", 'column -t -s , "{file}"', "Display aligned comma-separated columns."),
])

add_profile("Files - Dos2Unix Information", "dos2unix", "Files", [
    ("Line ending information", 'dos2unix -i "{file}"', "Inspect line endings without converting the file."),
])

add_profile("Files - Unix2Dos Information", "unix2dos", "Files", [
    ("Line ending information", 'unix2dos -i "{file}"', "Inspect line endings without converting the file."),
])

add_profile("Files - NCdu", "ncdu", "Files", [
    ("Read-only disk browser", 'ncdu -r "{directory}"', "Open an interactive read-only disk usage browser."),
])

add_profile("Files - Dust", "dust", "Files", [
    ("Directory usage", 'dust "{directory}"', "Display a graphical terminal summary of directory usage."),
])

add_profile("Files - DUF", "duf", "Files", [
    ("Storage overview", "duf", "Display filesystem usage."),
    ("JSON storage overview", "duf --json", "Display structured filesystem usage."),
])


# ==================================================
# DATABASE AND DEVELOPMENT
# ==================================================

add_profile("Development - PostgreSQL Utilities", "pg_config", "Development", [
    ("Version", "pg_config --version", "Display PostgreSQL development version."),
    ("Build configuration", "pg_config --configure", "Display PostgreSQL build configuration."),
])

add_profile("Development - MariaDB Client", "mariadb", "Development", [
    ("Client version", "mariadb --version", "Display installed database client version."),
])

add_profile("Development - Redis CLI", "redis-cli", "Development", [
    ("Client version", "redis-cli --version", "Display installed Redis client version."),
])

add_profile("Development - Git Configuration", "git", "Development", [
    ("Repository root", 'git -C "{repository}" rev-parse --show-toplevel', "Identify the root directory of a local repository."),
    ("Current branch", 'git -C "{repository}" branch --show-current', "Display the current branch."),
    ("Latest commit", 'git -C "{repository}" show --stat HEAD', "Display the latest commit summary."),
    ("Repository tags", 'git -C "{repository}" tag -l', "Display local repository tags."),
])

add_profile("Development - PyTest", "pytest", "Development", [
    ("Version", "pytest --version", "Display installed test framework version."),
    ("Run project tests", 'pytest -v "{test_directory}"', "Run tests from a trusted local project."),
])

add_profile("Development - Python Unittest", "python3", "Development", [
    ("Run unit tests", 'python3 -m unittest discover -s "{test_directory}" -v', "Run unit tests from a trusted local project."),
])

add_profile("Development - Pandoc", "pandoc", "Development", [
    ("Version", "pandoc --version", "Display document converter version."),
    ("Input formats", "pandoc --list-input-formats", "Display supported input formats."),
    ("Output formats", "pandoc --list-output-formats", "Display supported output formats."),
    ("Convert Markdown to HTML output", 'pandoc -f markdown -t html "{file}"', "Display converted HTML without changing the source."),
])

add_profile("Development - Graphviz", "dot", "Development", [
    ("Version", "dot -V", "Display installed graph renderer version."),
    ("Render SVG diagram", 'dot -Tsvg "{graph_file}" -o "{new_output_file}"', "Render a local graph definition to a new SVG file."),
])

add_profile("Development - DBeaver", "dbeaver", "Applications", [
    ("Launch database manager", "dbeaver", "Open the graphical database management environment."),
])

add_profile("Development - Qt Designer", "designer", "Applications", [
    ("Launch interface designer", "designer", "Open the Qt graphical interface designer."),
])

add_profile("Development - Qt Linguist", "linguist", "Applications", [
    ("Launch translation editor", "linguist", "Open the Qt translation editor."),
])


# ==================================================
# ADDITIONAL GRAPHICAL APPLICATIONS
# ==================================================

add_profile("Applications - Remmina", "remmina", "Applications", [
    ("Launch remote desktop manager", "remmina", "Open the remote desktop management application."),
])

add_profile("Applications - GNOME Disks", "gnome-disks", "Applications", [
    ("Launch disk manager", "gnome-disks", "Open graphical storage management."),
])

add_profile("Applications - Qalculate", "qalculate-gtk", "Applications", [
    ("Launch calculator", "qalculate-gtk", "Open the scientific calculator."),
])

add_profile("Applications - Xfce Screenshooter", "xfce4-screenshooter", "Applications", [
    ("Open screenshot utility", "xfce4-screenshooter", "Open the desktop screenshot utility."),
])

add_profile("Applications - Xfce Display", "xfce4-display-settings", "Applications", [
    ("Display settings", "xfce4-display-settings", "Open graphical display configuration."),
])

add_profile("Applications - Xfce Appearance", "xfce4-appearance-settings", "Applications", [
    ("Appearance settings", "xfce4-appearance-settings", "Open desktop appearance configuration."),
])

add_profile("Applications - Xfce Keyboard", "xfce4-keyboard-settings", "Applications", [
    ("Keyboard settings", "xfce4-keyboard-settings", "Open keyboard configuration."),
])

add_profile("Applications - Xfce Mouse", "xfce4-mouse-settings", "Applications", [
    ("Mouse settings", "xfce4-mouse-settings", "Open mouse configuration."),
])

add_profile("Applications - Xfce Session", "xfce4-session-settings", "Applications", [
    ("Session settings", "xfce4-session-settings", "Open session and startup configuration."),
])

add_profile("Applications - Xfce Window Manager", "xfwm4-settings", "Applications", [
    ("Window manager settings", "xfwm4-settings", "Open window manager configuration."),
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
        assert profile["commands"]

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
    print(" BLUECORE ARCHON - KALI TOOL LIBRARY V6")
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
    print(f"V6 profiles: {len(profiles)}")
    print(f"V6 commands: {command_count}")
    print(f"Total profiles: {previous_profiles + len(profiles)}")
    print(f"Total commands: {previous_commands + command_count}")
    print()
    print(f"Output: {OUTPUT}")
    print("New duplicate profile names: NONE")
    print("New identical command templates: NONE")
    print("JSON validation: PASSED")
    print("Previous libraries: PRESERVED")
    print("Archon application: UNCHANGED")
    print("No commands executed.")
    print("=" * 58)


if __name__ == "__main__":
    export_library()
