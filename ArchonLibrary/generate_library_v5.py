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
    ROOT / "BlueCore_Archon_Kali_Library_V3.json",
    ROOT / "BlueCore_Archon_Kali_Library_V4.json",
]

OUTPUT = ROOT / "BlueCore_Archon_Kali_Library_V5.json"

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
# NETWORK MONITORING
# ==================================================

add_profile("Network - BMon", "bmon", "Network", [
    ("Bandwidth monitor", "bmon", "Open interactive local bandwidth monitoring in a native terminal."),
    ("Version", "bmon --version", "Display installed version."),
])

add_profile("Network - IPTraf NG", "iptraf-ng", "Network", [
    ("Traffic monitor", "iptraf-ng", "Open interactive local traffic monitoring when permitted."),
])

add_profile("Network - NLoad", "nload", "Network", [
    ("Bandwidth monitor", "nload", "Display incoming and outgoing bandwidth in a native terminal."),
    ("Selected interface", 'nload "{interface}"', "Monitor bandwidth on a local interface."),
])

add_profile("Network - IFStat", "ifstat", "Network", [
    ("Interface traffic", "ifstat 1 10", "Collect ten interface traffic measurements."),
    ("Selected interface", 'ifstat -i "{interface}" 1 10', "Monitor a selected local interface."),
])

add_profile("Network - SAR", "sar", "Network", [
    ("Interface statistics", "sar -n DEV 1 5", "Collect local interface statistics."),
    ("TCP statistics", "sar -n TCP 1 5", "Collect local TCP statistics."),
    ("Socket statistics", "sar -n SOCK 1 5", "Collect local socket statistics."),
    ("CPU statistics", "sar -u 1 5", "Collect CPU utilization statistics."),
    ("Memory statistics", "sar -r 1 5", "Collect memory utilization statistics."),
])

add_profile("Network - MII Tool", "mii-tool", "Network", [
    ("Ethernet link status", "mii-tool", "Inspect local Ethernet link status."),
    ("Detailed link information", "mii-tool -v", "Display detailed Ethernet link information."),
])

add_profile("Network - Networkctl", "networkctl", "Network", [
    ("Interface inventory", "networkctl list --no-pager", "Display local network interfaces."),
    ("Network status", "networkctl status --no-pager", "Display local network status."),
    ("Interface status", 'networkctl status "{interface}" --no-pager', "Inspect a selected interface."),
])

add_profile("Network - TC Statistics", "tc", "Network", [
    ("Queue statistics", 'tc -s qdisc show dev "{interface}"', "Inspect local traffic queue statistics."),
    ("Class statistics", 'tc -s class show dev "{interface}"', "Display local traffic class statistics."),
])

add_profile("Network - Avahi Browse", "avahi-browse", "Network", [
    ("Local service announcements", "avahi-browse -a -t", "Display locally advertised mDNS services."),
])

add_profile("Network - IP Route Local", "ip", "Network", [
    ("Routing rules", "ip rule show", "Display local IPv4 routing policy."),
    ("IPv6 routing rules", "ip -6 rule show", "Display local IPv6 routing policy."),
    ("All routing tables", "ip route show table all", "Display local routing tables."),
])


# ==================================================
# DIGITAL FORENSICS
# ==================================================

add_profile("Kali - Foremost", "foremost", "Forensics", [
    ("Audit image contents", 'foremost -w -i "{disk_image}" -o "{new_output_directory}"', "Generate an audit report for a local image."),
    ("Version", "foremost -V", "Display installed version."),
])

add_profile("Kali - Scalpel", "scalpel", "Forensics", [
    ("Audit image", 'scalpel -p -o "{new_output_directory}" "{disk_image}"', "Perform an audit-only examination of a local image."),
    ("Help", "scalpel -h", "Display supported options."),
])

add_profile("Kali - Sleuth Kit BLKLS", "blkls", "Forensics", [
    ("Version", "blkls -V", "Display installed version."),
])

add_profile("Kali - Sleuth Kit TSK Recover", "tsk_recover", "Forensics", [
    ("Recover allocated files", 'tsk_recover -a "{disk_image}" "{new_output_directory}"', "Recover allocated files from an authorized local disk image."),
    ("Version", "tsk_recover -V", "Display installed version."),
])

add_profile("Kali - Sleuth Kit TSK Gettimes", "tsk_gettimes", "Forensics", [
    ("Filesystem timeline", 'tsk_gettimes "{disk_image}"', "Generate filesystem timestamp records from a local image."),
    ("Version", "tsk_gettimes -V", "Display installed version."),
])

add_profile("Kali - Mactime", "mactime", "Forensics", [
    ("Generate timeline", 'mactime -b "{body_file}"', "Generate a timeline from existing filesystem timestamp records."),
    ("CSV timeline", 'mactime -d -b "{body_file}"', "Display timeline records in CSV format."),
])

add_profile("Kali - DFXML", "fiwalk", "Forensics", [
    ("Filesystem inventory", 'fiwalk "{disk_image}"', "Inspect filesystem records in a local disk image."),
])

add_profile("Kali - Bulk Extractor", "bulk_extractor", "Forensics", [
    ("Version", "bulk_extractor -V", "Display installed version."),
    ("Scanner documentation", "bulk_extractor -h", "Display scanner configuration documentation."),
])

add_profile("Kali - XZCat", "xzcat", "Forensics", [
    ("Read compressed evidence", 'xzcat "{file}"', "Display decompressed local file content."),
])

add_profile("Kali - CAB Extract", "cabextract", "Forensics", [
    ("List CAB contents", 'cabextract -l "{archive}"', "Display Microsoft cabinet archive contents."),
    ("Test CAB archive", 'cabextract -t "{archive}"', "Verify cabinet archive integrity."),
])

add_profile("Kali - RPM Archive", "rpm", "Forensics", [
    ("Package metadata", 'rpm -qip "{package_file}"', "Inspect local RPM package metadata."),
    ("Package contents", 'rpm -qlp "{package_file}"', "Display files contained in an RPM package."),
    ("Package requirements", 'rpm -qpR "{package_file}"', "Display RPM package dependencies."),
])

add_profile("Kali - Debian Archive", "dpkg-deb", "Forensics", [
    ("Package information", 'dpkg-deb -I "{package_file}"', "Inspect Debian package metadata."),
    ("Package contents", 'dpkg-deb -c "{package_file}"', "Display files contained in a Debian package."),
    ("Package control fields", 'dpkg-deb -f "{package_file}"', "Display Debian package control fields."),
])

add_profile("Kali - ZIP Information", "zipinfo", "Forensics", [
    ("Archive inventory", 'zipinfo "{archive}"', "Inspect ZIP archive entries."),
    ("Detailed archive information", 'zipinfo -v "{archive}"', "Display detailed ZIP metadata."),
    ("Filenames only", 'zipinfo -1 "{archive}"', "Display archive filenames."),
])

add_profile("Kali - ISO Information", "isoinfo", "Forensics", [
    ("ISO metadata", 'isoinfo -d -i "{disk_image}"', "Inspect ISO filesystem metadata."),
    ("ISO file listing", 'isoinfo -f -i "{disk_image}"', "Display ISO filesystem contents."),
])

add_profile("Kali - WIM Information", "wimlib-imagex", "Forensics", [
    ("Image metadata", 'wimlib-imagex info "{image}"', "Inspect Windows imaging format metadata."),
    ("Verify image", 'wimlib-imagex verify "{image}"', "Verify WIM image integrity."),
])

add_profile("Kali - HDF5 Dump", "h5dump", "Forensics", [
    ("Dataset headers", 'h5dump -H "{file}"', "Inspect HDF5 dataset structure."),
    ("File contents", 'h5dump -n "{file}"', "Display HDF5 object names."),
])


# ==================================================
# DEFENSIVE SECURITY
# ==================================================

add_profile("Defensive - OpenSCAP", "oscap", "Defensive", [
    ("Security content information", 'oscap info "{content_file}"', "Inspect local SCAP security content."),
    ("Validate XCCDF content", 'oscap xccdf validate "{content_file}"', "Validate local security benchmark content."),
    ("Version", "oscap --version", "Display installed version."),
])

add_profile("Defensive - Grype", "grype", "Defensive", [
    ("Local dependency audit", 'grype "dir:{directory}"', "Review vulnerabilities in local software dependencies."),
    ("Audit existing SBOM", 'grype "sbom:{sbom_file}"', "Review an existing software inventory."),
    ("Version", "grype version", "Display installed version."),
])

add_profile("Defensive - Semgrep", "semgrep", "Defensive", [
    ("Local source review", 'semgrep scan --config "{rules_file}" "{directory}"', "Review local source using supplied static analysis rules."),
    ("JSON findings", 'semgrep scan --json --config "{rules_file}" "{directory}"', "Display structured static analysis findings."),
    ("Version", "semgrep --version", "Display installed version."),
])

add_profile("Defensive - RUFF", "ruff", "Defensive", [
    ("Python source review", 'ruff check "{directory}"', "Review local Python source without applying fixes."),
    ("JSON findings", 'ruff check --output-format json "{directory}"', "Display structured Python analysis findings."),
])

add_profile("Defensive - NPM Audit", "npm", "Defensive", [
    ("Dependency audit", 'npm --prefix "{directory}" audit', "Review known vulnerabilities in project dependencies."),
    ("JSON audit", 'npm --prefix "{directory}" audit --json', "Display structured dependency audit findings."),
])

add_profile("Defensive - GPG Verification", "gpgv", "Defensive", [
    ("Verify detached signature", 'gpgv --keyring "{keyring}" "{signature}" "{data_file}"', "Verify a signature using a specified trusted keyring."),
    ("Version", "gpgv --version", "Display installed version."),
])

add_profile("Defensive - SSH Agent", "ssh-add", "Defensive", [
    ("Agent fingerprints", "ssh-add -l", "Display fingerprints of identities loaded in the local SSH agent."),
])

add_profile("Defensive - Systemd Delta", "systemd-delta", "Defensive", [
    ("Configuration overrides", "systemd-delta --no-pager", "Review local systemd configuration overrides."),
])

add_profile("Defensive - APT Configuration", "apt-config", "Defensive", [
    ("APT configuration", "apt-config dump", "Inspect package manager configuration."),
])

add_profile("Defensive - Audit Report", "aureport", "Defensive", [
    ("Audit summary", "aureport --summary", "Display a summary of local audit records."),
    ("Authentication report", "aureport --auth --summary", "Summarize local authentication audit events."),
    ("Login report", "aureport --login --summary", "Summarize local login audit events."),
])


# ==================================================
# BACKUP AND ARCHIVE MANAGEMENT
# ==================================================

add_profile("Backup - Rsync", "rsync", "Backup", [
    ("Preview directory backup", 'rsync -avn -- "{source_directory}/" "{destination_directory}/"', "Preview a local directory backup without copying files."),
    ("Copy directory", 'rsync -av -- "{source_directory}/" "{destination_directory}/"', "Copy local files to a selected backup directory. Existing matching files may be updated."),
    ("Checksum comparison", 'rsync -avnc -- "{source_directory}/" "{destination_directory}/"', "Preview differences using file checksums."),
])

add_profile("Backup - Restic", "restic", "Backup", [
    ("Repository snapshots", 'restic -r "{repository}" snapshots', "Display snapshots in an existing backup repository."),
    ("Repository integrity", 'restic -r "{repository}" check', "Verify backup repository integrity."),
    ("Repository statistics", 'restic -r "{repository}" stats', "Display backup repository statistics."),
])

add_profile("Backup - Borg", "borg", "Backup", [
    ("Version", "borg --version", "Display installed Borg version."),
    ("Repository documentation", "borg help", "Display backup repository commands."),
])

add_profile("Backup - Rclone", "rclone", "Backup", [
    ("Local directory listing", 'rclone lsf "{directory}"', "List files in a selected directory."),
    ("Directory size", 'rclone size "{directory}"', "Calculate total file count and size."),
    ("Preview copy", 'rclone copy --dry-run "{source_directory}" "{destination_directory}"', "Preview a copy operation without transferring files."),
])

add_profile("Backup - ZIP Creation", "zip", "Backup", [
    ("Create directory archive", 'zip -r "{new_archive}" "{directory}"', "Create a ZIP archive. Use a new archive filename."),
    ("Verify archive", 'zip -T "{archive}"', "Verify ZIP archive integrity."),
])

add_profile("Backup - TAR Creation", "tar", "Backup", [
    ("Create gzip archive", 'tar -czf "{new_archive}" -C "{parent_directory}" "{directory_name}"', "Create a compressed backup using a new archive filename."),
    ("Create XZ archive", 'tar -cJf "{new_archive}" -C "{parent_directory}" "{directory_name}"', "Create an XZ-compressed backup using a new filename."),
])

add_profile("Backup - GPG Encryption", "gpg", "Cryptography", [
    ("Encrypt backup file", 'gpg --symmetric --cipher-algo AES256 --output "{new_encrypted_file}" "{file}"', "Encrypt a local backup using a passphrase."),
    ("Decrypt backup file", 'gpg --output "{new_output_file}" --decrypt "{encrypted_file}"', "Decrypt a local backup into a selected output file."),
])

add_profile("Backup - Age", "age", "Cryptography", [
    ("Passphrase encryption", 'age -p -o "{new_encrypted_file}" "{file}"', "Encrypt a local file using a passphrase."),
    ("Decrypt file", 'age -d -o "{new_output_file}" "{encrypted_file}"', "Decrypt a local file."),
])


# ==================================================
# SYSTEM MAINTENANCE
# ==================================================

add_profile("System - APT Maintenance", "apt-get", "System", [
    ("Check dependencies", "apt-get check", "Check package dependency consistency."),
    ("Preview upgrade", "apt-get -s upgrade", "Simulate package upgrades without installing them."),
    ("Preview full upgrade", "apt-get -s dist-upgrade", "Simulate a full dependency-aware upgrade."),
    ("Preview autoremove", "apt-get -s autoremove", "Preview packages eligible for automatic removal."),
])

add_profile("System - APT Inventory", "apt", "System", [
    ("Upgradeable packages", "apt list --upgradable", "Display packages with available upgrades."),
    ("Installed packages", "apt list --installed", "Display installed packages."),
    ("Package information", 'apt show "{package}"', "Inspect package metadata."),
])

add_profile("System - Dpkg Audit", "dpkg", "System", [
    ("Package consistency audit", "dpkg --audit", "Check for incomplete package installations."),
    ("Package verification", 'dpkg --verify "{package}"', "Verify installed package files."),
])

add_profile("System - Deborphan", "deborphan", "System", [
    ("Orphaned libraries", "deborphan", "Display potentially unused library packages."),
])

add_profile("System - Needrestart", "needrestart", "System", [
    ("Restart requirements", "needrestart -b -r l", "List services requiring restart without restarting them."),
])

add_profile("System - Systemd CGroup", "systemd-cgls", "System", [
    ("Control group tree", "systemd-cgls --no-pager", "Display local control group hierarchy."),
])

add_profile("System - Systemd CGroup Top", "systemd-cgtop", "System", [
    ("Resource snapshot", "systemd-cgtop -b -n 1", "Display control group resource consumption."),
])

add_profile("System - Prlimit", "prlimit", "System", [
    ("Current resource limits", "prlimit", "Display process resource limits."),
    ("Process resource limits", 'prlimit --pid "{pid}"', "Inspect resource limits of a local process."),
])

add_profile("System - Taskset", "taskset", "System", [
    ("Process CPU affinity", 'taskset -pc "{pid}"', "Display CPU affinity of a local process."),
])

add_profile("System - IPCS", "ipcs", "System", [
    ("IPC inventory", "ipcs -a", "Display local interprocess communication resources."),
    ("Shared memory", "ipcs -m", "Display shared memory segments."),
    ("Semaphore inventory", "ipcs -s", "Display semaphore resources."),
    ("Message queues", "ipcs -q", "Display message queue resources."),
])

add_profile("System - LSIPC", "lsipc", "System", [
    ("IPC overview", "lsipc", "Display interprocess communication resource information."),
    ("Shared memory details", "lsipc -m", "Display shared memory information."),
])

add_profile("System - GetPCaps", "getpcaps", "Defensive", [
    ("Process capabilities", 'getpcaps "{pid}"', "Inspect capabilities assigned to a local process."),
])

add_profile("System - Capsh", "capsh", "Defensive", [
    ("Current capabilities", "capsh --print", "Display current process capability configuration."),
])


# ==================================================
# DEVELOPMENT UTILITIES
# ==================================================

add_profile("Development - Python Venv", "python3", "Development", [
    ("Virtual environment help", "python3 -m venv --help", "Display virtual environment options."),
    ("Create virtual environment", 'python3 -m venv "{new_environment}"', "Create a Python virtual environment in a new directory."),
])

add_profile("Development - Pip", "pip3", "Development", [
    ("Installed packages", "pip3 list", "Display installed Python distributions."),
    ("Dependency consistency", "pip3 check", "Check installed dependency consistency."),
    ("Package details", 'pip3 show "{package}"', "Display installed Python package metadata."),
    ("Requirements inventory", "pip3 freeze", "Display installed Python package versions."),
])

add_profile("Development - Pipx", "pipx", "Development", [
    ("Installed applications", "pipx list", "Display isolated Python applications."),
    ("Environment information", "pipx environment", "Display Pipx environment configuration."),
])

add_profile("Development - Black", "black", "Development", [
    ("Check formatting", 'black --check "{directory}"', "Check Python formatting without changing files."),
    ("Preview formatting changes", 'black --diff "{file}"', "Display proposed formatting changes."),
])

add_profile("Development - Mypy", "mypy", "Development", [
    ("Type check file", 'mypy "{file}"', "Check Python type annotations."),
    ("Type check project", 'mypy "{directory}"', "Check a local Python project."),
])

add_profile("Development - Radon", "radon", "Development", [
    ("Code complexity", 'radon cc -s "{directory}"', "Calculate Python cyclomatic complexity."),
    ("Maintainability index", 'radon mi -s "{directory}"', "Calculate Python maintainability metrics."),
    ("Raw code metrics", 'radon raw "{directory}"', "Display source code statistics."),
])

add_profile("Development - CLOC", "cloc", "Development", [
    ("Project line count", 'cloc "{directory}"', "Count source lines by programming language."),
    ("JSON code statistics", 'cloc --json "{directory}"', "Display structured source statistics."),
])

add_profile("Development - Git Statistics", "git", "Development", [
    ("Repository contributors", 'git -C "{repository}" shortlog -sn HEAD', "Display commit counts by contributor."),
    ("Tracked files", 'git -C "{repository}" ls-files', "Display tracked repository files."),
    ("Repository integrity", 'git -C "{repository}" fsck --full', "Check local Git object integrity."),
    ("Repository size", 'git -C "{repository}" count-objects -vH', "Display repository storage statistics."),
    ("Recent file changes", 'git -C "{repository}" log --stat -5', "Display recent commit file statistics."),
])

add_profile("Development - Git LFS", "git-lfs", "Development", [
    ("Version", "git-lfs version", "Display installed Git LFS version."),
    ("Environment", "git-lfs env", "Display Git LFS configuration."),
])

add_profile("Development - Ninja", "ninja", "Development", [
    ("Version", "ninja --version", "Display installed build tool version."),
    ("Build tools", "ninja -t list", "Display available Ninja inspection tools."),
])

add_profile("Development - Meson", "meson", "Development", [
    ("Version", "meson --version", "Display installed Meson version."),
    ("Build targets", 'meson introspect --targets "{build_directory}"', "Inspect configured build targets."),
    ("Build dependencies", 'meson introspect --dependencies "{build_directory}"', "Inspect configured build dependencies."),
])

add_profile("Development - LLVM NM", "llvm-nm", "Development", [
    ("Symbol inventory", 'llvm-nm "{binary}"', "Display object file symbols."),
    ("Demangled symbols", 'llvm-nm -C "{binary}"', "Display readable C++ symbols."),
])

add_profile("Development - LLVM Objdump", "llvm-objdump", "Development", [
    ("Object headers", 'llvm-objdump -f "{binary}"', "Inspect object file headers."),
    ("Section inventory", 'llvm-objdump -h "{binary}"', "Display object sections."),
    ("Disassembly", 'llvm-objdump -d "{binary}"', "Inspect local binary instructions."),
])


# ==================================================
# HARDWARE AND PERFORMANCE
# ==================================================

add_profile("Hardware - LSTopology", "lstopo", "Hardware", [
    ("Hardware topology", "lstopo --of console", "Display processor and hardware topology."),
    ("Graphical topology", "lstopo", "Open hardware topology visualization when supported."),
])

add_profile("Hardware - HWInfo", "hwinfo", "Hardware", [
    ("Hardware summary", "hwinfo --short", "Display hardware inventory."),
    ("CPU information", "hwinfo --cpu", "Inspect processor information."),
    ("Storage information", "hwinfo --disk", "Inspect storage hardware."),
    ("Graphics information", "hwinfo --gfxcard", "Inspect graphics hardware."),
])

add_profile("Hardware - Inxi", "inxi", "Hardware", [
    ("System overview", "inxi -F", "Display system and hardware overview."),
    ("Graphics information", "inxi -G", "Display graphics hardware information."),
    ("Network hardware", "inxi -N", "Display network hardware information."),
    ("Storage information", "inxi -D", "Display storage hardware information."),
    ("Battery information", "inxi -B", "Display reported battery information."),
])

add_profile("Hardware - Fastfetch", "fastfetch", "Hardware", [
    ("System overview", "fastfetch", "Display system and hardware information."),
    ("JSON inventory", "fastfetch --format json", "Display structured system information."),
])

add_profile("Hardware - Neofetch", "neofetch", "Hardware", [
    ("System overview", "neofetch", "Display operating system and hardware information."),
])

add_profile("Hardware - XVideo Information", "xvinfo", "Hardware", [
    ("Video acceleration information", "xvinfo", "Display XVideo extension information."),
])

add_profile("Hardware - VAAPI", "vainfo", "Hardware", [
    ("Video acceleration capabilities", "vainfo", "Display available video acceleration profiles."),
])

add_profile("Hardware - Vulkan", "vulkaninfo", "Hardware", [
    ("Vulkan summary", "vulkaninfo --summary", "Display Vulkan graphics capabilities."),
])

add_profile("Hardware - OpenCL", "clinfo", "Hardware", [
    ("OpenCL platforms", "clinfo -l", "Display OpenCL platforms and devices."),
    ("OpenCL information", "clinfo", "Display OpenCL device capabilities."),
])

add_profile("Hardware - CPU Frequency", "cpupower", "Hardware", [
    ("CPU frequency information", "cpupower frequency-info", "Display CPU frequency configuration."),
    ("Idle state information", "cpupower idle-info", "Display CPU idle state information."),
])

add_profile("Hardware - PowerTOP", "powertop", "Hardware", [
    ("Version", "powertop --version", "Display installed version."),
    ("Power monitoring", "powertop", "Open interactive power monitoring when permitted."),
])


# ==================================================
# GRAPHICAL APPLICATIONS
# ==================================================

add_profile("Applications - Autopsy", "autopsy", "Applications", [
    ("Launch Autopsy", "autopsy", "Start the local forensic analysis interface."),
])

add_profile("Applications - Cutter", "cutter", "Applications", [
    ("Launch Cutter", "cutter", "Open the graphical binary analysis environment."),
    ("Open binary", 'cutter "{binary}"', "Open a local binary for inspection."),
])

add_profile("Applications - Okteta", "okteta", "Applications", [
    ("Launch hex editor", "okteta", "Open the graphical hexadecimal editor."),
    ("Open file", 'okteta "{file}"', "Open a local binary file."),
])

add_profile("Applications - Filelight", "filelight", "Applications", [
    ("Launch disk visualizer", "filelight", "Open graphical disk usage visualization."),
])

add_profile("Applications - KDiff3", "kdiff3", "Applications", [
    ("Compare files", 'kdiff3 "{first_file}" "{second_file}"', "Open graphical file comparison."),
    ("Compare directories", 'kdiff3 "{first_directory}" "{second_directory}"', "Open graphical directory comparison."),
])

add_profile("Applications - LibreOffice", "libreoffice", "Applications", [
    ("Launch office suite", "libreoffice", "Open the office suite."),
    ("View document", 'libreoffice --view "{file}"', "Open a local document in viewing mode."),
])

add_profile("Applications - Atril", "atril", "Applications", [
    ("Open PDF", 'atril "{file}"', "Open a local document."),
])

add_profile("Applications - Evince", "evince", "Applications", [
    ("Open PDF", 'evince "{file}"', "Open a local PDF document."),
])

add_profile("Applications - Ristretto", "ristretto", "Applications", [
    ("Open image", 'ristretto "{image}"', "Open a local image."),
])

add_profile("Applications - GIMP", "gimp", "Applications", [
    ("Launch image editor", "gimp", "Open GIMP."),
    ("Open image", 'gimp "{image}"', "Open a local image for editing."),
])

add_profile("Applications - Inkscape", "inkscape", "Applications", [
    ("Launch vector editor", "inkscape", "Open Inkscape."),
    ("Open vector image", 'inkscape "{file}"', "Open a local vector image."),
])

add_profile("Applications - VLC", "vlc", "Applications", [
    ("Launch media player", "vlc", "Open VLC."),
    ("Play local media", 'vlc "{file}"', "Play a local media file."),
])

add_profile("Applications - Audacity", "audacity", "Applications", [
    ("Launch audio editor", "audacity", "Open Audacity."),
    ("Open audio file", 'audacity "{file}"', "Open a local audio file."),
])

add_profile("Applications - Synaptic", "synaptic", "Applications", [
    ("Launch package manager", "synaptic", "Open the graphical package manager when permitted."),
])

add_profile("Applications - Network Connections", "nm-connection-editor", "Applications", [
    ("Open network connections", "nm-connection-editor", "Open NetworkManager connection settings."),
])

add_profile("Applications - Bluetooth Manager", "blueman-manager", "Applications", [
    ("Open Bluetooth manager", "blueman-manager", "Open graphical Bluetooth management."),
])

add_profile("Applications - PulseAudio Control", "pavucontrol", "Applications", [
    ("Open audio settings", "pavucontrol", "Open graphical audio controls."),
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
    print(" BLUECORE ARCHON - KALI TOOL LIBRARY V5")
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
    print(f"V5 profiles: {len(profiles)}")
    print(f"V5 commands: {command_count}")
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
