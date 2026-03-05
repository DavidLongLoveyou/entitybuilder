import sys
import json
import random


def generate_variations(nap_config):
    """Generates variations of NAP fields to avoid 100% exact match footprint."""
    variations = dict(nap_config.get("nap", {}))

    # Bio rotation
    if "bios" in nap_config:
        bio_keys = list(nap_config["bios"].keys())
        if bio_keys:
            chosen = random.choice(bio_keys)
            variations["bio"] = nap_config["bios"][chosen]
            for k, v in nap_config["bios"].items():
                variations[f"bio_{k}"] = v

    # Address abbreviation swap
    if "address" in variations:
        addr = variations["address"]
        swaps = {
            "St": "Street", "Ave": "Avenue", "Blvd": "Boulevard",
            "Rd": "Road", "Dr": "Drive", "Ln": "Lane", "Ct": "Court"
        }
        for short, full in swaps.items():
            if f" {short} " in addr or addr.endswith(f" {short}"):
                if random.choice([True, False]):
                    variations["address"] = addr.replace(short, full)
                break
            elif f" {full} " in addr or addr.endswith(f" {full}"):
                if random.choice([True, False]):
                    variations["address"] = addr.replace(full, short)
                break

    # Phone format variation
    if "phone" in variations:
        phone = variations["phone"]
        if random.choice([True, False]) and " " in phone:
            variations["phone"] = phone.replace(" ", "-")
        elif random.choice([True, False]) and "-" in phone:
            variations["phone"] = phone.replace("-", " ")

    # First/Last name split
    if "name" in variations:
        parts = variations["name"].split(' ', 1)
        variations["first_name"] = parts[0]
        variations["last_name"] = parts[1] if len(parts) > 1 else ""

    # Attach money site
    variations["money_site"] = nap_config.get("money_site", "")

    # Niche keywords pass-through
    if "niche_keywords" in nap_config:
        variations["niche_keywords"] = nap_config["niche_keywords"]

    return variations


if __name__ == "__main__":
    # Support both CLI arg and stdin pipe
    input_text = None
    if len(sys.argv) >= 2:
        input_text = sys.argv[1]
    elif not sys.stdin.isatty():
        input_text = sys.stdin.read().strip()

    if not input_text:
        print(json.dumps({"success": False, "error": "Provide JSON as argument or via stdin pipe"}))
        sys.exit(1)

    try:
        data = json.loads(input_text)
        result = generate_variations(data)
        print(json.dumps({"success": True, "variations": result}, ensure_ascii=False))
    except json.JSONDecodeError as e:
        print(json.dumps({"success": False, "error": f"Invalid JSON: {e}"}))
        sys.exit(1)
