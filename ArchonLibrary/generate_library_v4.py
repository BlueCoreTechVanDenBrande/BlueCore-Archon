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
]

OUTPUT = ROOT / "BlueCore_Archon_Kali_Library_V4.json"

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
# CONTAINER MANAGEMENT
# ==================================================

add_profile("Containers - Docker", "docker", "Containers", [
    ("Running containers", "docker ps", "Display running local containers."),
    ("All containers", "docker ps -a", "Display local container inventory."),
    ("Local images", "docker images", "Display installed container images."),
    ("Storage usage", "docker system df", "Display Docker storage consumption."),
    ("Container statistics", "docker stats --no-stream", "Display container resource usage."),
    ("Container logs", 'docker logs --tail 100 "{container}"', "Display recent logs from a local container."),
    ("Network inventory", "docker network ls", "Display local Docker networks."),
    ("Volume inventory", "docker volume ls", "Display local Docker volumes."),
])

add_profile("Containers - Podman", "podman", "Containers", [
    ("Running containers", "podman ps", "Display running containers."),
    ("All containers", "podman ps -a", "Display local container inventory."),
    ("Local images", "podman images", "Display installed images."),
    ("Storage usage", "podman system df", "Display container storage usage."),
    ("Container statistics", "podman stats --no-stream", "Display container resource usage."),
    ("Container logs", 'podman logs --tail 100 "{container}"', "Display recent container logs."),
])

add_profile("Containers - Buildah", "buildah", "Containers", [
    ("Local images", "buildah images", "Display local container images."),
    ("Working containers", "buildah containers", "Display working containers."),
    ("Version", "buildah --version", "Display installed version."),
])

add_profile("Containers - Skopeo", "skopeo", "Containers", [
    ("Inspect OCI archive", 'skopeo inspect "oci-archive:{archive}"', "Inspect a local OCI image archive."),
    ("Inspect Docker archive", 'skopeo inspect "docker-archive:{archive}"', "Inspect a local Docker image archive."),
])

add_profile("Containers - Trivy", "trivy", "Defensive", [
    ("Local project audit", 'trivy filesystem --scanners vuln "{directory}"', "Review local software dependencies."),
    ("Configuration audit", 'trivy config "{directory}"', "Review local configuration files."),
    ("Version", "trivy --version", "Display installed version."),
])

add_profile("Containers - Syft", "syft", "Defensive", [
    ("Directory SBOM", 'syft "dir:{directory}"', "Generate a local software inventory."),
    ("JSON SBOM", 'syft "dir:{directory}" -o json', "Display software inventory as JSON."),
    ("CycloneDX SBOM", 'syft "dir:{directory}" -o cyclonedx-json', "Display a CycloneDX software inventory."),
])


# ==================================================
# SYSTEM SECURITY AND ADMINISTRATION
# ==================================================

add_profile("Defensive - AIDE", "aide", "Defensive", [
    ("Integrity check", "aide --check", "Check files against an existing integrity database."),
    ("Configuration check", "aide --config-check", "Validate AIDE configuration."),
    ("Version", "aide --version", "Display installed version."),
])

add_profile("Defensive - RKHunter", "rkhunter", "Defensive", [
    ("Local security check", "rkhunter --check --skip-keypress", "Check local system security indicators."),
    ("Configuration check", "rkhunter --config-check", "Validate local configuration."),
    ("Version", "rkhunter --version", "Display installed version."),
])

add_profile("Defensive - Chkrootkit", "chkrootkit", "Defensive", [
    ("Local system check", "chkrootkit", "Check local system indicators."),
    ("Available checks", "chkrootkit -l", "Display supported checks."),
])

add_profile("Defensive - Semanage", "semanage", "Defensive", [
    ("SELinux port policies", "semanage port -l", "Display configured SELinux port policies."),
    ("File context policies", "semanage fcontext -l", "Display SELinux file context policies."),
])

add_profile("Defensive - SELinux Status", "sestatus", "Defensive", [
    ("SELinux status", "sestatus", "Display SELinux configuration status."),
])

add_profile("Defensive - SSH Configuration", "sshd", "Defensive", [
    ("Validate configuration", "sshd -t", "Check local SSH server configuration."),
    ("Effective configuration", "sshd -T", "Display effective local SSH configuration."),
])

add_profile("Defensive - Nginx Configuration", "nginx", "Defensive", [
    ("Validate configuration", "nginx -t", "Check local Nginx configuration."),
    ("Build information", "nginx -V", "Display installed build information."),
])

add_profile("Defensive - Apache Configuration", "apache2ctl", "Defensive", [
    ("Validate configuration", "apache2ctl configtest", "Check local Apache configuration."),
    ("Loaded modules", "apache2ctl -M", "Display configured Apache modules."),
    ("Virtual host configuration", "apache2ctl -S", "Display local virtual host configuration."),
])

add_profile("System - Sysctl", "sysctl", "System", [
    ("Kernel settings", "sysctl -a", "Display available kernel settings."),
    ("IP forwarding status", "sysctl net.ipv4.ip_forward", "Inspect IPv4 forwarding configuration."),
    ("Kernel release", "sysctl kernel.osrelease", "Display kernel release."),
])

add_profile("System - LSLogins", "lslogins", "System", [
    ("Account inventory", "lslogins", "Display local account information."),
    ("User accounts", "lslogins -u", "Display regular user accounts."),
    ("System accounts", "lslogins -s", "Display system accounts."),
])

add_profile("System - LSNS", "lsns", "System", [
    ("Namespace inventory", "lsns", "Display local Linux namespaces."),
    ("Network namespaces", "lsns -t net", "Display network namespace inventory."),
    ("Mount namespaces", "lsns -t mnt", "Display mount namespace inventory."),
])

add_profile("System - Swapon", "swapon", "System", [
    ("Swap inventory", "swapon --show", "Display active swap devices."),
])

add_profile("System - LSLocks", "lslocks", "System", [
    ("File locks", "lslocks", "Display current local file locks."),
])

add_profile("System - Fuser", "fuser", "System", [
    ("File usage", 'fuser -v "{file}"', "Identify processes using a local file."),
    ("Filesystem usage", 'fuser -vm "{mountpoint}"', "Inspect processes using a filesystem."),
])

add_profile("System - PS Tree", "pstree", "System", [
    ("Process tree", "pstree", "Display local process hierarchy."),
    ("Process identifiers", "pstree -p", "Display process tree with identifiers."),
    ("User transitions", "pstree -u", "Display process tree with user transitions."),
])


# ==================================================
# DIGITAL FORENSICS
# ==================================================

add_profile("Kali - Volatility 3", "vol", "Forensics", [
    ("Memory image information", 'vol -f "{memory_image}" windows.info', "Inspect a Windows memory image."),
    ("Offline process inventory", 'vol -f "{memory_image}" windows.pslist', "Display processes recorded in a Windows memory image."),
    ("Offline Linux process inventory", 'vol -f "{memory_image}" linux.pslist', "Display processes recorded in a Linux memory image."),
])

add_profile("Kali - AFFInfo", "affinfo", "Forensics", [
    ("Image information", 'affinfo "{disk_image}"', "Inspect AFF evidence image metadata."),
])

add_profile("Kali - AFFVerify", "affverify", "Forensics", [
    ("Verify evidence", 'affverify "{disk_image}"', "Verify AFF evidence integrity."),
])

add_profile("Kali - JPEG EXIF", "exif", "Forensics", [
    ("Read EXIF metadata", 'exif "{image}"', "Display image EXIF metadata."),
    ("List EXIF tags", "exif --list-tags", "Display supported EXIF tags."),
])

add_profile("Kali - Read PST", "readpst", "Forensics", [
    ("Version", "readpst -V", "Display installed version."),
])

add_profile("Kali - PST Listing", "lspst", "Forensics", [
    ("Inspect PST archive", 'lspst "{pst_file}"', "Display contents of a local PST archive."),
])

add_profile("Kali - Liblnk Information", "lnkinfo", "Forensics", [
    ("Windows shortcut metadata", 'lnkinfo "{shortcut_file}"', "Inspect Windows shortcut metadata."),
])

add_profile("Kali - Registry Information", "regfinfo", "Forensics", [
    ("Registry hive information", 'regfinfo "{registry_file}"', "Inspect a local Windows registry hive."),
])

add_profile("Kali - EVTX Information", "evtxinfo", "Forensics", [
    ("Event log information", 'evtxinfo "{event_log}"', "Inspect a Windows event log file."),
])

add_profile("Kali - EVTX Export", "evtxexport", "Forensics", [
    ("Read saved event log", 'evtxexport "{event_log}"', "Display events from a local EVTX file."),
])

add_profile("Kali - VHD Information", "vhdinfo", "Forensics", [
    ("Virtual disk information", 'vhdinfo "{disk_image}"', "Inspect VHD image metadata."),
])

add_profile("Kali - QCOW Information", "qcowinfo", "Forensics", [
    ("QCOW image information", 'qcowinfo "{disk_image}"', "Inspect QCOW image metadata."),
])

add_profile("Kali - VMDK Information", "vmdkinfo", "Forensics", [
    ("Virtual disk information", 'vmdkinfo "{disk_image}"', "Inspect VMDK image metadata."),
])

add_profile("Kali - BDE Information", "bdeinfo", "Forensics", [
    ("Volume information", 'bdeinfo "{disk_image}"', "Inspect BitLocker volume metadata."),
])

add_profile("Kali - Sleuth Kit HFind", "hfind", "Forensics", [
    ("Version", "hfind -V", "Display installed version."),
    ("Hash database lookup", 'hfind "{hash_database}" "{hash_value}"', "Look up a checksum in an existing local hash database."),
])


# ==================================================
# STORAGE AND RECOVERY
# ==================================================

add_profile("Recovery - QEMU Image", "qemu-img", "Recovery", [
    ("Image information", 'qemu-img info "{disk_image}"', "Display virtual disk image metadata."),
    ("Image consistency", 'qemu-img check "{disk_image}"', "Check supported virtual disk images without repairs."),
    ("Compare images", 'qemu-img compare "{first_image}" "{second_image}"', "Compare virtual disk image contents."),
])

add_profile("Recovery - NTFSInfo", "ntfsinfo", "Recovery", [
    ("NTFS volume information", 'ntfsinfo -m "{filesystem_image}"', "Inspect NTFS volume metadata."),
])

add_profile("Recovery - NTFSLS", "ntfsls", "Recovery", [
    ("NTFS root directory", 'ntfsls "{filesystem_image}"', "Display files in an NTFS image."),
    ("Detailed directory listing", 'ntfsls -l "{filesystem_image}"', "Display detailed NTFS directory entries."),
])

add_profile("Recovery - XFS Check", "xfs_repair", "Recovery", [
    ("Read-only consistency check", 'xfs_repair -n "{filesystem_image}"', "Check an unmounted XFS image without repairs."),
])

add_profile("Recovery - Btrfs", "btrfs", "Recovery", [
    ("Filesystem inventory", "btrfs filesystem show", "Display Btrfs filesystem inventory."),
    ("Filesystem usage", 'btrfs filesystem usage "{mountpoint}"', "Display Btrfs allocation statistics."),
    ("Device statistics", 'btrfs device stats "{mountpoint}"', "Display Btrfs device error counters."),
])

add_profile("Recovery - LVM Physical Volumes", "pvs", "Recovery", [
    ("Physical volumes", "pvs", "Display LVM physical volumes."),
    ("Detailed physical volumes", "pvs -v", "Display detailed physical volume information."),
])

add_profile("Recovery - LVM Volume Groups", "vgs", "Recovery", [
    ("Volume groups", "vgs", "Display LVM volume groups."),
])

add_profile("Recovery - LVM Logical Volumes", "lvs", "Recovery", [
    ("Logical volumes", "lvs", "Display LVM logical volumes."),
    ("All logical volumes", "lvs -a", "Display all logical volumes."),
])

add_profile("Recovery - MDADM", "mdadm", "Recovery", [
    ("RAID inventory", "mdadm --detail --scan", "Display configured RAID arrays."),
    ("Array information", 'mdadm --detail "{device}"', "Inspect a local RAID array."),
    ("Member metadata", 'mdadm --examine "{device}"', "Inspect RAID member metadata."),
])


# ==================================================
# DEVELOPMENT AND SOFTWARE INSPECTION
# ==================================================

add_profile("Development - CMake", "cmake", "Development", [
    ("Version", "cmake --version", "Display installed version."),
    ("Available generators", "cmake --help", "Display available build generators."),
    ("Supported modules", "cmake --help-module-list", "Display available CMake modules."),
])

add_profile("Development - Make", "make", "Development", [
    ("Version", "make --version", "Display installed version."),
])

add_profile("Development - Rust", "rustc", "Development", [
    ("Compiler version", "rustc --version", "Display Rust compiler version."),
    ("Detailed version", "rustc -vV", "Display detailed compiler information."),
    ("Supported targets", "rustc --print target-list", "Display supported compilation targets."),
])

add_profile("Development - Cargo", "cargo", "Development", [
    ("Version", "cargo --version", "Display installed version."),
    ("Installed applications", "cargo install --list", "Display installed Cargo applications."),
])

add_profile("Development - Go", "go", "Development", [
    ("Version", "go version", "Display Go version."),
    ("Compiler platform", "go env GOOS GOARCH", "Display configured compilation platform."),
    ("Binary build information", 'go version -m "{binary}"', "Inspect Go executable build metadata."),
])

add_profile("Development - NodeJS", "node", "Development", [
    ("Runtime version", "node --version", "Display NodeJS version."),
    ("Check script syntax", 'node --check "{file}"', "Validate JavaScript syntax without running the script."),
])

add_profile("Development - NPM", "npm", "Development", [
    ("Version", "npm --version", "Display NPM version."),
    ("Global packages", "npm list -g --depth=0", "Display installed global packages."),
    ("Project dependencies", 'npm --prefix "{directory}" list --depth=0', "Display installed project dependencies."),
])

add_profile("Development - Ruby", "ruby", "Development", [
    ("Runtime version", "ruby --version", "Display Ruby version."),
    ("Check syntax", 'ruby -c "{file}"', "Check Ruby source syntax."),
])

add_profile("Development - Gem", "gem", "Development", [
    ("Installed gems", "gem list --local", "Display locally installed Ruby gems."),
    ("Version", "gem --version", "Display installed version."),
])

add_profile("Development - Perl", "perl", "Development", [
    ("Runtime version", "perl -v", "Display Perl runtime version."),
    ("Build configuration", "perl -V", "Display Perl build configuration."),
])

add_profile("Development - PHP", "php", "Development", [
    ("Runtime version", "php -v", "Display PHP version."),
    ("Check syntax", 'php -l "{file}"', "Check PHP source syntax."),
    ("Loaded modules", "php -m", "Display loaded PHP modules."),
])

add_profile("Development - Doxygen", "doxygen", "Development", [
    ("Version", "doxygen --version", "Display installed version."),
])

add_profile("Development - CTags", "ctags", "Development", [
    ("Supported languages", "ctags --list-languages", "Display supported source languages."),
    ("Supported fields", "ctags --list-fields", "Display available tag fields."),
    ("Version", "ctags --version", "Display installed version."),
])

add_profile("Development - Ripgrep", "rg", "Development", [
    ("Search source files", 'rg -n -- "{pattern}" "{directory}"', "Search local source files."),
    ("List project files", 'rg --files "{directory}"', "Display searchable project files."),
    ("Supported file types", "rg --type-list", "Display supported file types."),
])

add_profile("Development - Clang Format", "clang-format", "Development", [
    ("Preview formatted source", 'clang-format "{file}"', "Display formatted source without changing the file."),
    ("Version", "clang-format --version", "Display installed version."),
])


# ==================================================
# IMAGE AND MEDIA INSPECTION
# ==================================================

add_profile("Media - ImageMagick Identify", "identify", "Media", [
    ("Image properties", 'identify "{image}"', "Display image properties."),
    ("Detailed image information", 'identify -verbose "{image}"', "Display detailed image metadata."),
])

add_profile("Media - SoXI", "soxi", "Media", [
    ("Audio information", 'soxi "{audio_file}"', "Display audio properties."),
    ("Audio duration", 'soxi -D "{audio_file}"', "Display audio duration."),
    ("Sample rate", 'soxi -r "{audio_file}"', "Display audio sample rate."),
])

add_profile("Media - FLAC", "flac", "Media", [
    ("Verify FLAC file", 'flac -t "{audio_file}"', "Check FLAC audio integrity."),
    ("Version", "flac --version", "Display installed version."),
])

add_profile("Media - MetaFLAC", "metaflac", "Media", [
    ("Audio metadata", 'metaflac --list "{audio_file}"', "Display FLAC metadata."),
    ("Sample rate", 'metaflac --show-sample-rate "{audio_file}"', "Display audio sample rate."),
])

add_profile("Media - OggInfo", "ogginfo", "Media", [
    ("OGG audio information", 'ogginfo "{audio_file}"', "Inspect OGG audio properties."),
])

add_profile("Media - WebP Info", "webpinfo", "Media", [
    ("WebP information", 'webpinfo "{image}"', "Inspect WebP image structure."),
])

add_profile("Media - SVG Rendering", "rsvg-convert", "Media", [
    ("Version", "rsvg-convert --version", "Display installed version."),
])


# ==================================================
# GRAPHICAL UTILITIES
# ==================================================

add_profile("Applications - GParted", "gparted", "Applications", [
    ("Launch GParted", "gparted", "Open the graphical partition manager."),
])

add_profile("Applications - Disk Usage Analyzer", "baobab", "Applications", [
    ("Launch disk analyzer", "baobab", "Open the graphical disk usage analyzer."),
])

add_profile("Applications - Mousepad", "mousepad", "Applications", [
    ("Launch text editor", "mousepad", "Open the text editor."),
    ("Open text file", 'mousepad "{file}"', "Open a local text file."),
])

add_profile("Applications - Thunar", "thunar", "Applications", [
    ("Launch file manager", "thunar", "Open the graphical file manager."),
    ("Open directory", 'thunar "{directory}"', "Open a local directory."),
])

add_profile("Applications - Meld", "meld", "Applications", [
    ("Compare files", 'meld "{first_file}" "{second_file}"', "Open a graphical file comparison."),
    ("Compare directories", 'meld "{first_directory}" "{second_directory}"', "Open a graphical directory comparison."),
])

add_profile("Applications - SQLite Browser", "sqlitebrowser", "Applications", [
    ("Launch database browser", "sqlitebrowser", "Open the SQLite database browser."),
    ("Open database", 'sqlitebrowser "{database}"', "Open a local SQLite database."),
])

add_profile("Applications - GHex", "ghex", "Applications", [
    ("Launch hex editor", "ghex", "Open the graphical hexadecimal editor."),
    ("Open binary file", 'ghex "{file}"', "Open a local binary file."),
])

add_profile("Applications - Bless", "bless", "Applications", [
    ("Launch hex editor", "bless", "Open the Bless hexadecimal editor."),
])

add_profile("Applications - Geany", "geany", "Applications", [
    ("Launch source editor", "geany", "Open the Geany development environment."),
    ("Open source file", 'geany "{file}"', "Open a local source file."),
])

add_profile("Applications - Xarchiver", "xarchiver", "Applications", [
    ("Launch archive manager", "xarchiver", "Open the graphical archive manager."),
])

add_profile("Applications - QTerminal", "qterminal", "Applications", [
    ("Open terminal", "qterminal", "Open a native terminal."),
    ("Open terminal in directory", 'qterminal --workdir "{directory}"', "Open a native terminal in a selected directory."),
])

add_profile("Applications - Xfce Task Manager", "xfce4-taskmanager", "Applications", [
    ("Launch task manager", "xfce4-taskmanager", "Open graphical process monitoring."),
])

add_profile("Applications - Xfce Settings", "xfce4-settings-manager", "Applications", [
    ("Open desktop settings", "xfce4-settings-manager", "Open the Xfce settings manager."),
])

add_profile("Applications - Xfce Power Manager", "xfce4-power-manager-settings", "Applications", [
    ("Open power settings", "xfce4-power-manager-settings", "Open desktop power configuration."),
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
    print(" BLUECORE ARCHON - KALI TOOL LIBRARY V4")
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
    print(f"V4 profiles: {len(profiles)}")
    print(f"V4 commands: {command_count}")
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
