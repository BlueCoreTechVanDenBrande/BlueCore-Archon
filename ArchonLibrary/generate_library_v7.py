import json
import re
import shlex
import shutil
import subprocess

from pathlib import Path
from datetime import datetime


# ==================================================
# CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parent

APP_VERSION = "1.0.0"
SCHEMA_VERSION = 1

MAX_PROFILES = 500
MAX_COMMANDS = 10000
MAX_FILE_SIZE = 10 * 1024 * 1024

OUTPUT_PREFIX = "BlueCore_Archon_Kali_Library_V7"

PREVIOUS_LIBRARIES = [
    ROOT / "BlueCore_Archon_Kali_Library.json",
    *[
        ROOT / f"BlueCore_Archon_Kali_Library_V{v}.json"
        for v in range(2, 7)
    ],
]

COLORS = {
    "information-gathering": "#164d65",
    "vulnerability": "#805b35",
    "web": "#795326",
    "database": "#795326",
    "passwords": "#365d78",
    "wireless": "#356b72",
    "reverse-engineering": "#61458a",
    "exploitation": "#805044",
    "sniffing-spoofing": "#164d65",
    "post-exploitation": "#65552f",
    "forensics": "#61458a",
    "reporting": "#17527a",
    "social-engineering": "#534978",
    "hardware": "#46566b",
    "crypto-stego": "#365d78",
    "fuzzing": "#795326",
    "identify": "#164d65",
    "detect": "#285c50",
    "protect": "#285c50",
    "respond": "#805b35",
    "recover": "#486b42",
    "general": "#142c40",
}

IMPORTANT_TOOLS = {
    "nmap": "Nmap",
    "sqlmap": "SQLMap",
    "john": "John the Ripper",
    "hashcat": "Hashcat",
    "burpsuite": "Burp Suite",
    "zaproxy": "OWASP ZAP",
    "metasploit-framework": "Metasploit Framework",
    "nikto": "Nikto",
    "aircrack-ng": "Aircrack-ng",
    "hydra": "Hydra",
    "gophish": "Gophish",
    "maltego": "Maltego",
    "exploitdb": "Exploit Database",
    "ghidra": "Ghidra",
    "bettercap": "Bettercap",
    "ettercap-text-only": "Ettercap",
    "wireshark": "Wireshark",
    "netcat-openbsd": "Netcat",
    "gobuster": "Gobuster",
    "dirb": "DIRB",
    "dirbuster": "DirBuster",
    "ffuf": "FFUF",
    "wfuzz": "WFuzz",
    "whatweb": "WhatWeb",
    "wpscan": "WPScan",
    "theharvester": "theHarvester",
    "recon-ng": "Recon-ng",
    "amass": "Amass",
    "dnsrecon": "DNSRecon",
    "dnsenum": "DNSEnum",
    "masscan": "Masscan",
    "medusa": "Medusa",
    "cewl": "CeWL",
    "crunch": "Crunch",
    "responder": "Responder",
    "netexec": "NetExec",
    "impacket-scripts": "Impacket",
    "set": "Social Engineering Toolkit",
    "beef-xss": "BeEF",
    "msfpc": "MSFPC",
    "radare2": "Radare2",
    "binwalk": "Binwalk",
    "volatility3": "Volatility 3",
    "autopsy": "Autopsy",
    "sleuthkit": "Sleuth Kit",
    "foremost": "Foremost",
    "scalpel": "Scalpel",
    "exiftool": "ExifTool",
    "libimage-exiftool-perl": "ExifTool",
    "yara": "YARA",
    "lynis": "Lynis",
    "suricata": "Suricata",
    "snort": "Snort",
    "zeek": "Zeek",
    "kismet": "Kismet",
    "reaver": "Reaver",
    "bully": "Bully",
    "wifite": "Wifite",
    "hcxdumptool": "HCXDumpTool",
    "hcxtools": "HCXTools",
    "pixiewps": "PixieWPS",
    "macchanger": "MACChanger",
    "proxychains4": "ProxyChains",
    "tor": "Tor",
    "chisel": "Chisel",
    "socat": "Socat",
    "feroxbuster": "Feroxbuster",
    "nuclei": "Nuclei",
    "rustscan": "RustScan",
    "bloodhound": "BloodHound",
    "enum4linux": "Enum4linux",
    "enum4linux-ng": "Enum4linux-ng",
    "smbmap": "SMBMap",
    "hashid": "HashID",
    "hash-identifier": "Hash Identifier",
    "ophcrack": "Ophcrack",
    "airgeddon": "Airgeddon",
    "mitmproxy": "Mitmproxy",
    "testssl.sh": "TestSSL",
    "sslscan": "SSLScan",
    "sslyze": "SSLyze",
    "skipfish": "Skipfish",
    "commix": "Commix",
    "davtest": "DAVTest",
    "yersinia": "Yersinia",
    "hping3": "HPing3",
    "tcpflow": "TCPFlow",
    "ngrep": "NGrep",
    "p0f": "P0f",
    "stegseek": "Stegseek",
    "steghide": "Steghide",
    "outguess": "OutGuess",
    "zsteg": "Zsteg",
    "apktool": "APKTool",
    "jadx": "JADX",
    "dex2jar": "Dex2Jar",
    "frida-tools": "Frida",
    "objection": "Objection",
    "firmware-mod-kit": "Firmware Mod Kit",
    "flashrom": "Flashrom",
    "openvas": "OpenVAS",
    "gvm": "Greenbone Vulnerability Management",
    "maltego": "Maltego",
    "spiderfoot": "SpiderFoot",
}


# ==================================================
# PACKAGE METADATA
# ==================================================

def run_metadata_command(arguments):

    result = subprocess.run(
        arguments,
        capture_output=True,
        text=True,
        timeout=120,
        check=True
    )

    return result.stdout


def load_installed_packages():

    output = run_metadata_command([
        "dpkg-query",
        "-W",
        "-f=${Package}\t${db:Status-Status}\t"
        "${Section}\t${Depends}\t${Recommends}\t"
        "${binary:Summary}\n"
    ])

    packages = {}

    for line in output.splitlines():

        fields = line.split("\t", 5)

        if len(fields) != 6:
            continue

        name, status, section, depends, recommends, summary = fields

        if status != "installed":
            continue

        packages[name] = {
            "section": section,
            "depends": depends,
            "recommends": recommends,
            "summary": summary,
        }

    return packages


def dependency_names(value):

    names = set()

    for group in value.split(","):

        for alternative in group.split("|"):

            match = re.match(
                r"\s*([a-z0-9][a-z0-9+.-]*)",
                alternative
            )

            if match:
                names.add(match.group(1))

    return names


# ==================================================
# PREVIOUS LIBRARIES
# ==================================================

existing_names = set()
existing_executables = set()

previous_profiles = 0
previous_commands = 0

for path in PREVIOUS_LIBRARIES:

    data = json.loads(
        path.read_text(encoding="utf-8")
    )

    assert data["format"] == "bluecore-archon"
    assert data["schema_version"] == SCHEMA_VERSION

    for profile in data["profiles"]:

        existing_names.add(
            profile["name"].casefold()
        )

        previous_profiles += 1
        previous_commands += len(profile["commands"])

        for command in profile["commands"]:

            arguments = shlex.split(command["command"])

            if arguments:
                existing_executables.add(
                    Path(arguments[0]).name
                )


# ==================================================
# DISCOVER KALI TOOL PACKAGES
# ==================================================

packages = load_installed_packages()

categories = {}

metapackages = sorted(
    name for name in packages
    if name.startswith("kali-tools-")
)

for meta in metapackages:

    category = meta.removeprefix("kali-tools-")

    metadata = packages[meta]

    dependencies = dependency_names(
        metadata["depends"] + "," + metadata["recommends"]
    )

    for package in dependencies:

        if package not in packages:
            continue

        if package.startswith("kali-"):
            continue

        categories.setdefault(package, set()).add(category)

for package in IMPORTANT_TOOLS:

    if package in packages:
        categories.setdefault(package, set()).add("general")


# ==================================================
# DISCOVER PACKAGE EXECUTABLES AND MANUALS
# ==================================================

def package_files(package):

    try:
        return run_metadata_command([
            "dpkg-query", "-L", package
        ]).splitlines()

    except subprocess.SubprocessError:
        return []


def executable_names(files):

    result = set()

    for filename in files:

        path = Path(filename)

        if str(path.parent) not in {
            "/usr/bin",
            "/usr/sbin",
            "/bin",
            "/sbin",
        }:
            continue

        if shutil.which(path.name):
            result.add(path.name)

    return sorted(result)


def manual_names(files):

    result = set()

    for filename in files:

        match = re.search(
            r"/man[18]/([^/]+)\.([18])"
            r"(?:\.(?:gz|xz|bz2|zst))?$",
            filename
        )

        if match:
            result.add(
                (match.group(1), match.group(2))
            )

    return sorted(result)


# ==================================================
# GENERATE PROFILES
# ==================================================

profiles = []
skipped = []
already_covered = []

for package in sorted(categories):

    files = package_files(package)
    executables = executable_names(files)
    manuals = manual_names(files)

    if not executables and not manuals:
        if package not in IMPORTANT_TOOLS:
            skipped.append(package)
            continue

    if executables and all(
        executable in existing_executables
        for executable in executables
    ):
        already_covered.append(package)
        continue

    display_name = IMPORTANT_TOOLS.get(
        package,
        package
    )

    profile_name = f"Kali - {display_name}"

    if profile_name.casefold() in existing_names:
        already_covered.append(package)
        continue

    category_options = sorted(categories[package])

    category = next(
        (
            item for item in category_options
            if item in COLORS and item != "general"
        ),
        "general"
    )

    color = COLORS[category]

    description = (
        packages[package]["summary"]
        or f"Installed Kali package: {package}"
    )

    records = []

    def add_command(title, arguments, details):

        command = shlex.join(arguments)

        records.append({
            "name": title[:100],
            "command": command,
            "description": details[:1000],
            "working_directory": "",
            "variables": [],
            "favorite": False,
            "appearance": {
                "color": color,
                "icon": "None"
            }
        })

    add_command(
        "Package information",
        ["dpkg-query", "-s", package],
        description
    )

    add_command(
        "Installed files",
        ["dpkg-query", "-L", package],
        f"Display installed files belonging to {package}."
    )

    if shutil.which("man"):

        for manual, section in manuals[:15]:

            add_command(
                f"Manual - {manual} ({section})",
                ["man", "-P", "cat", section, manual],
                f"Display installed documentation for {manual}."
            )

    profiles.append({
        "name": profile_name[:100],
        "commands": records
    })

    existing_names.add(profile_name.casefold())


# ==================================================
# VALIDATE AND EXPORT
# ==================================================

def export_batch(batch, output):

    command_count = sum(
        len(profile["commands"])
        for profile in batch
    )

    assert 0 < len(batch) <= MAX_PROFILES
    assert 0 < command_count <= MAX_COMMANDS

    names = set()

    for profile in batch:

        assert 0 < len(profile["name"]) <= 100
        assert profile["name"].casefold() not in names

        names.add(profile["name"].casefold())

        assert profile["commands"]

        for command in profile["commands"]:

            assert 0 < len(command["name"]) <= 100
            assert shlex.split(command["command"])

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
        "profile_count": len(batch),
        "command_count": command_count,
        "profiles": batch,
    }

    encoded = (
        json.dumps(
            payload,
            indent=2,
            ensure_ascii=False
        ) + "\n"
    ).encode("utf-8")

    assert len(encoded) <= MAX_FILE_SIZE

    temporary = output.with_suffix(".json.tmp")

    temporary.write_bytes(encoded)

    assert json.loads(
        temporary.read_text(encoding="utf-8")
    ) == payload

    temporary.replace(output)

    print(f"\nOutput: {output}")
    print(f"Profiles: {len(batch)}")
    print(f"Commands: {command_count}")
    print(f"File size: {len(encoded):,} bytes")
    print("JSON validation: PASSED")


profiles.sort(
    key=lambda profile: profile["name"].casefold()
)

assert profiles, "No additional tool profiles discovered."

batches = []
batch = []
batch_commands = 0

for profile in profiles:

    count = len(profile["commands"])

    if batch and (
        len(batch) >= MAX_PROFILES
        or batch_commands + count > MAX_COMMANDS
    ):
        batches.append(batch)
        batch = []
        batch_commands = 0

    batch.append(profile)
    batch_commands += count

if batch:
    batches.append(batch)

print()
print("=" * 60)
print(" BLUECORE ARCHON - KALI TOOL LIBRARY V7")
print("=" * 60)
print(f"Installed packages: {len(packages)}")
print(f"Kali tool metapackages: {len(metapackages)}")
print(f"Discovered tool packages: {len(categories)}")
print(f"Previously covered packages: {len(already_covered)}")
print(f"Skipped dependency packages: {len(skipped)}")

for index, batch in enumerate(batches, start=1):

    if len(batches) == 1:
        filename = f"{OUTPUT_PREFIX}.json"
    else:
        filename = f"{OUTPUT_PREFIX}_Part{index:02d}.json"

    export_batch(batch, ROOT / filename)

print()
print("=" * 60)
print(" NEW TOOL PROFILES")
print("=" * 60)

for profile in profiles:

    print(
        f'{profile["name"]:<45}'
        f'{len(profile["commands"]):>3} commands'
    )

new_commands = sum(
    len(profile["commands"])
    for profile in profiles
)

print()
print("=" * 60)
print(" COMBINED LIBRARY TOTALS")
print("=" * 60)
print(f"Previous profiles: {previous_profiles}")
print(f"Previous commands: {previous_commands}")
print(f"V7 profiles: {len(profiles)}")
print(f"V7 commands: {new_commands}")
print(f"Total profiles: {previous_profiles + len(profiles)}")
print(f"Total commands: {previous_commands + new_commands}")
print(f"Import files generated: {len(batches)}")
print()
print("Previous libraries: PRESERVED")
print("Archon application: UNCHANGED")
print("Discovered security tools were not executed.")
print("=" * 60)
