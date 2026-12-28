import json
import re
import sys
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml

ROOT_DIR = Path(__file__).resolve().parent.parent
RULE_DIR = ROOT_DIR / "configs" / "wazuh" / "sigma-rules"
XML_CONFIGS = (
    ROOT_DIR / "configs" / "sysmon" / "sysmonconfig-export.xml",
    ROOT_DIR / "configs" / "wazuh" / "ossec-sanitized.conf",
    ROOT_DIR / "configs" / "pfsense" / "config-sanitized.xml",
)
JSON_CONFIGS = (
    ROOT_DIR / "configs" / "wazuh" / "ism-retention-policy.json",
)

REQUIRED_KEYS = ("id", "enabled", "status", "level", "metadata", "logsource", "detection", "mitre")
VALID_LEVELS = {"informational", "low", "medium", "high", "critical"}
VALID_STATUSES = {"stable", "experimental", "test", "deprecated", "unsupported"}
VALID_PRODUCTS = {"windows-soc"}
CONDITION_KEYWORDS = {"and", "or", "not"}
VALID_MODIFIERS = {
    "contains",
    "startswith",
    "endswith",
    "all",
    "windash",
    "base64",
    "base64offset",
    "wide",
    "re",
    "i",
    "m",
    "s",
    "cidr",
    "exists",
    "lt",
    "lte",
    "gt",
    "gte",
}
UNINDEXED_WCS_FIELDS = {"event.original"}
ALLOWED_WCS_FIELDS = {
    "destination.ip",
    "destination.port",
    "event.action",
    "event.category",
    "event.code",
    "event.kind",
    "event.outcome",
    "file.directory",
    "file.extension",
    "file.name",
    "file.path",
    "host.hostname",
    "message",
    "network.protocol",
    "network.transport",
    "observer.ingress.interface.name",
    "process.args",
    "process.command_line",
    "process.executable",
    "process.name",
    "process.parent.command_line",
    "process.parent.executable",
    "process.parent.name",
    "process.pid",
    "registry.key",
    "registry.path",
    "registry.value",
    "service.name",
    "source.ip",
    "source.port",
    "user.id",
    "user.name",
    "user.target.name",
    "wazuh.agent.groups",
    "wazuh.agent.id",
    "wazuh.agent.name",
    "wazuh.integration.category",
    "wazuh.integration.name",
    "wazuh.protocol.location",
}


def check_rule(path: Path, seen_ids: dict[str, str]) -> list[str]:
    try:
        rule = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        return [f"YAML lỗi: {exc}"]
    if not isinstance(rule, dict):
        return ["Tệp không phải đối tượng YAML hợp lệ"]

    errors = [f"Thiếu trường bắt buộc '{key}'" for key in REQUIRED_KEYS if key not in rule]

    rule_id = rule.get("id")
    if isinstance(rule_id, str):
        try:
            uuid.UUID(rule_id)
        except ValueError:
            errors.append(f"Giá trị id '{rule_id}' không đúng chuẩn UUID")
        if rule_id in seen_ids:
            errors.append(f"Trùng id với {seen_ids[rule_id]}")
        else:
            seen_ids[rule_id] = path.name
    elif "id" in rule:
        errors.append("Trường id phải là chuỗi UUID")

    if rule.get("level") not in VALID_LEVELS:
        errors.append(f"Giá trị level '{rule.get('level')}' không hợp lệ cho Wazuh 5.0")
    if rule.get("status") not in VALID_STATUSES:
        errors.append(f"Giá trị status '{rule.get('status')}' không hợp lệ cho Wazuh 5.0")

    metadata = rule.get("metadata")
    if not isinstance(metadata, dict) or not metadata.get("title"):
        errors.append("Thiếu metadata.title")

    logsource = rule.get("logsource")
    if not isinstance(logsource, dict):
        errors.append("Trường logsource không hợp lệ")
    elif logsource.get("product") not in VALID_PRODUCTS:
        errors.append(f"logsource.product '{logsource.get('product')}' không khớp Integration đã khai báo")

    detection = rule.get("detection")
    if not isinstance(detection, dict):
        errors.append("Trường detection không hợp lệ")
        return errors

    condition = detection.get("condition", "")
    if not isinstance(condition, str) or not condition.strip():
        errors.append("Thiếu biểu thức detection.condition")
        return errors

    used = set(re.findall(r"[A-Za-z_]\w*", condition)) - CONDITION_KEYWORDS
    defined = set(detection.keys()) - {"condition"}
    errors += [f"condition tham chiếu '{name}' chưa định nghĩa" for name in sorted(used - defined)]
    errors += [f"selection '{name}' khai báo nhưng không dùng trong condition" for name in sorted(defined - used)]

    for sel_name in sorted(defined):
        sel_block = detection[sel_name]
        if not isinstance(sel_block, dict):
            continue
        for raw_field, val in sel_block.items():
            parts = str(raw_field).split("|")
            field_name, modifiers = parts[0], parts[1:]
            if field_name in UNINDEXED_WCS_FIELDS:
                errors.append(f"{sel_name}: trường '{field_name}' không được đánh chỉ mục trên Wazuh 5.0")
            elif field_name not in ALLOWED_WCS_FIELDS:
                errors.append(f"{sel_name}: trường '{field_name}' không nằm trong danh mục WCS cho phép")
            for mod in modifiers:
                if mod not in VALID_MODIFIERS:
                    errors.append(f"{sel_name}: modifier '{mod}' trên '{raw_field}' không hợp lệ")
            if val is None or (isinstance(val, list) and not val):
                errors.append(f"{sel_name}: giá trị rỗng tại '{raw_field}'")

    return errors


def check_configs() -> list[tuple[str, list[str]]]:
    results = []
    for xml_path in XML_CONFIGS:
        rel = xml_path.relative_to(ROOT_DIR).as_posix()
        if not xml_path.exists():
            results.append((rel, ["Không tìm thấy tệp cấu hình"]))
            continue
        try:
            ET.parse(xml_path)
            results.append((rel, []))
        except ET.ParseError as exc:
            results.append((rel, [f"XML lỗi: {exc}"]))

    for json_path in JSON_CONFIGS:
        rel = json_path.relative_to(ROOT_DIR).as_posix()
        if not json_path.exists():
            results.append((rel, ["Không tìm thấy tệp cấu hình"]))
            continue
        try:
            json.loads(json_path.read_text(encoding="utf-8"))
            results.append((rel, []))
        except json.JSONDecodeError as exc:
            results.append((rel, [f"JSON lỗi: {exc}"]))

    return results


def main() -> int:
    files = sorted(RULE_DIR.glob("*.yml"))
    if not files:
        print(f"Không tìm thấy Sigma rule trong {RULE_DIR}")
        return 1

    seen_ids: dict[str, str] = {}
    failed = False

    for path in files:
        errors = check_rule(path, seen_ids)
        failed = failed or bool(errors)
        rel = path.relative_to(ROOT_DIR).as_posix()
        print(f"{'FAIL' if errors else 'OK  '} {rel}")
        for err in errors:
            print(f"     - {err}")

    for rel, errors in check_configs():
        failed = failed or bool(errors)
        print(f"{'FAIL' if errors else 'OK  '} {rel}")
        for err in errors:
            print(f"     - {err}")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
