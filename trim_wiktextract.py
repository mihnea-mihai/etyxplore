import json

INPUT_PATH = "input/wiktextract.jsonl"
OUTPUT_PATH = "input/trimmed-wiktextract.jsonl"


def trim_senses(senses):
    """Keep only the first 3 sense objects; from each keep 'glosses' and 'form_of'.

    A sense is kept when it has at least one of those keys — a pure form_of
    sense without glosses must survive, since build_edges.py's form_of pass
    reads senses[k].form_of[k].word from the trimmed json.
    """
    if not isinstance(senses, list):
        return senses
    trimmed = []
    for sense in senses[:3]:
        if isinstance(sense, dict):
            kept = {k: sense[k] for k in ("glosses", "form_of") if k in sense}
            if kept:
                trimmed.append(kept)
    return trimmed


def trim_etymology_templates(templates):
    """Keep all template objects but remove the 'expansion' node from each."""
    if not isinstance(templates, list):
        return templates
    trimmed = []
    for template in templates:
        if isinstance(template, dict):
            trimmed.append({k: v for k, v in template.items() if k != "expansion"})
        else:
            trimmed.append(template)
    return trimmed


def trim_line(line):
    obj = json.loads(line)
    result = {}
    for key in ("word", "lang_code", "lang", "pos", "etymology_number"):
        if key in obj:
            result[key] = obj[key]
    if "senses" in obj:
        result["senses"] = trim_senses(obj["senses"])
    if "etymology_templates" in obj:
        result["etymology_templates"] = trim_etymology_templates(obj["etymology_templates"])
    return result


def main():
    with open(INPUT_PATH, "r", encoding="utf-8") as fin, \
         open(OUTPUT_PATH, "w", encoding="utf-8") as fout:
        for line in fin:
            line = line.strip()
            if not line:
                continue
            trimmed = trim_line(line)
            fout.write(json.dumps(trimmed, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
