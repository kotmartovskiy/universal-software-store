from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Platform:
    os_family: str
    os_version: str | None
    cpu_arch: str | None
    abi: str | None = None
    memory_mb: int | None = None
    runtimes: tuple[str, ...] = ()
    available_tools: tuple[str, ...] = ()


@dataclass(frozen=True)
class Package:
    os_family: str
    os_version: str | None
    architecture: str | None
    fmt: str
    min_os_version: str | None = None
    max_os_version: str | None = None
    abi: str | None = None
    min_ram_mb: int | None = None
    runtime: str | None = None
    compatibility_layer: str | None = None
    emulator: str | None = None


@dataclass(frozen=True)
class Result:
    level: str
    score: int
    reason: str


_VERSION_RE = re.compile(r"^\\d+(?:\\.\\d+)*$")
_ARCH_ALIASES = {
    "x86_64": "amd64", "x64": "amd64", "i386": "x86",
    "i486": "x86", "i586": "x86", "i686": "x86",
    "arm64": "aarch64",
}


def _version(value: str | None) -> tuple[int, ...] | None:
    if value is None or not _VERSION_RE.fullmatch(value.strip()):
        return None
    return tuple(int(part) for part in value.strip().split("."))


def _version_cmp_key(value: tuple[int, ...]) -> tuple[int, ...]:
    return value + (0,) * (8 - len(value))


def _arch_relation(package_arch: str | None, device_arch: str | None) -> str:
    if not package_arch or not device_arch:
        return "unknown"
    p = _ARCH_ALIASES.get(package_arch.strip().lower(), package_arch.strip().lower())
    d = _ARCH_ALIASES.get(device_arch.strip().lower(), device_arch.strip().lower())
    if p == d:
        return "exact"
    if p in {"armv5", "armv6", "armv7"} and d in {"armv7", "armv8", "aarch64"}:
        return "conditional"
    if p == "x86" and d == "amd64":
        return "conditional"
    return "mismatch"


def compare(
    p: Package,
    d: Platform,
    dependency_states: tuple[str, ...] = (),
) -> Result:
    """Conservative static assessment; never a guarantee that a package executes."""
    reasons: list[str] = []
    score = 70

    if p.os_family.strip().lower() != d.os_family.strip().lower():
        requested_tool = p.compatibility_layer or p.emulator
        if requested_tool and requested_tool.lower() in {x.lower() for x in d.available_tools}:
            return Result("assisted", 65, f"OS family differs; {requested_tool} is declared available")
        if requested_tool:
            return Result("unknown", 20, f"OS family differs; required tool {requested_tool} is not confirmed available")
        return Result("unsupported", 0, f"OS family mismatch: package={p.os_family}, device={d.os_family}")

    pv, dv = _version(p.os_version), _version(d.os_version)
    min_v, max_v = _version(p.min_os_version), _version(p.max_os_version)
    if p.min_os_version and min_v is None or p.max_os_version and max_v is None:
        reasons.append("package OS version range is malformed; range cannot be evaluated")
        score -= 20
    elif p.min_os_version or p.max_os_version:
        if dv is None:
            reasons.append("device OS version is unknown or non-numeric")
            score -= 20
        elif min_v and _version_cmp_key(dv) < _version_cmp_key(min_v):
            return Result("unsupported", 0, "device OS is below package minimum version")
        elif max_v and _version_cmp_key(dv) > _version_cmp_key(max_v):
            return Result("unsupported", 0, "device OS is above package maximum version")
        else:
            score += 12
            reasons.append("device OS is inside declared package range")
    elif pv and dv and pv == dv:
        score += 15
        reasons.append("OS version exact")
    else:
        reasons.append("OS version compatibility is not established")
        score -= 10

    relation = _arch_relation(p.architecture, d.cpu_arch)
    if relation == "mismatch":
        return Result("unsupported", 0, f"CPU architecture mismatch: package={p.architecture}, device={d.cpu_arch}")
    if relation == "exact":
        score += 10
        reasons.append("CPU architecture exact")
    elif relation == "conditional":
        score += 2
        reasons.append("CPU architecture conditionally compatible; ABI/loader support must be verified")
    else:
        reasons.append("CPU architecture unknown")
        score -= 15

    if p.abi:
        if not d.abi:
            reasons.append(f"required ABI {p.abi} is not known on device")
            score -= 15
        elif p.abi.lower() != d.abi.lower():
            return Result("unsupported", 0, f"ABI mismatch: package={p.abi}, device={d.abi}")
        else:
            score += 5
            reasons.append("ABI exact")
    else:
        reasons.append("package ABI is unspecified")
        score -= 10

    if p.min_ram_mb is not None:
        if d.memory_mb is None:
            reasons.append("RAM requirement cannot be verified")
            score -= 10
        elif d.memory_mb < p.min_ram_mb:
            return Result("unsupported", 0, f"insufficient RAM: requires {p.min_ram_mb} MB, device has {d.memory_mb} MB")
        else:
            reasons.append("RAM requirement satisfied")

    if p.runtime:
        if p.runtime.lower() in {x.lower() for x in d.runtimes}:
            score += 3
            reasons.append(f"runtime available: {p.runtime}")
        else:
            return Result("unknown", max(0, min(score, 69)), f"required runtime {p.runtime} is not confirmed available")

    normalized_dependencies = {state.lower() for state in dependency_states}
    if "missing" in normalized_dependencies:
        return Result("unsupported", 0, "one or more required dependencies are missing")
    if "unknown" in normalized_dependencies:
        reasons.append("one or more dependencies are unresolved")
        score -= 15
    if normalized_dependencies - {"confirmed", "missing", "unknown"}:
        return Result("unknown", max(0, min(score, 69)), "invalid dependency state supplied")

    requested_tool = p.compatibility_layer or p.emulator
    if requested_tool:
        if requested_tool.lower() in {x.lower() for x in d.available_tools}:
            return Result("assisted", max(55, min(score, 94)), f"{requested_tool} is declared available; " + "; ".join(reasons))
        return Result("unknown", max(0, min(score, 69)), f"required tool {requested_tool} is not confirmed available; " + "; ".join(reasons))

    # 'native' is reserved for fully evidenced, exact matches. A score alone cannot promote unknowns.
    evidence_complete = (
        relation == "exact"
        and bool(p.abi and d.abi and p.abi.lower() == d.abi.lower())
        and bool(pv and dv and pv == dv)
        and "unknown" not in normalized_dependencies
    )
    if evidence_complete and score >= 95:
        return Result("native", min(score, 100), "; ".join(reasons))
    return Result("partial", max(0, min(score, 89)), "; ".join(reasons))
