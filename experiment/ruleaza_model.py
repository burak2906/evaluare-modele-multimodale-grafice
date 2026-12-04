"""
Ruleaza Qwen3-VL pe setul inghetat, in conditiile A (imagine) si B (imagine + tabel).

Fiecare apel se scrie imediat, ca o linie JSON, deci o rulare intrerupta se reia cu
aceeasi comanda. Langa rezultate se salveaza <iesire>.meta.json: amprente, versiuni, GPU.

Exemple:
    python ruleaza_model.py --split dev --iesire rezultate/dev/v1.jsonl
    python ruleaza_model.py --split test --repetari 3 --iesire rezultate/test/final.jsonl

Pe test ruleaza doar dupa ingheata_protocol.py si doar daca nimic nu s-a schimbat de atunci.
"""
import argparse
import json
import platform
import subprocess
import time
from pathlib import Path

from comun import (AICI, CONDITII, DATASET, amprente, citeste_json, citeste_text,
                   construieste_prompt, diferente_protocol, itemi)


def plan_apeluri(lista, repetari):
    """Ordinea apelurilor: A si B alternate pe item, cu ordinea inversata de la un item
    la altul si de la o repetare la alta, ca latenta sa nu depinda de cine e primul."""
    for rep in range(1, repetari + 1):
        for k, item in enumerate(lista):
            ordine = CONDITII if (k + rep) % 2 else CONDITII[::-1]
            for conditie in ordine:
                yield item, conditie, rep


def e_degenerat(text):
    """fp16 poate da NaN, care se vede ca acelasi caracter repetat ('!!!!!')."""
    t = "".join(text.split())
    return len(t) >= 20 and len(set(t)) <= 2


class Model:
    def __init__(self, cfg):
        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor
        self.torch, self.cfg = torch, cfg
        self.processor = AutoProcessor.from_pretrained(cfg["model_id"], revision=cfg["revision"])
        self.processor.image_processor.size = {
            "shortest_edge": cfg["min_pixels"], "longest_edge": cfg["max_pixels"]}
        self.model = AutoModelForImageTextToText.from_pretrained(
            cfg["model_id"], revision=cfg["revision"], dtype=getattr(torch, cfg["dtype"]),
            attn_implementation=cfg["attn_implementation"], device_map="auto").eval()

    def _sincronizeaza(self):
        for i in range(self.torch.cuda.device_count()):
            self.torch.cuda.synchronize(i)

    def genereaza(self, cale_imagine, prompt):
        from PIL import Image
        t0 = time.perf_counter()
        with Image.open(cale_imagine) as im:
            imagine = im.convert("RGB")
        mesaje = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": prompt}]}]
        text = self.processor.apply_chat_template(mesaje, tokenize=False, add_generation_prompt=True)
        intrare = self.processor(text=[text], images=[imagine], return_tensors="pt").to(self.model.device)
        self._sincronizeaza()
        t1 = time.perf_counter()
        with self.torch.inference_mode():
            # generation_config-ul modelului are do_sample=True, temperature=0.7
            iesire = self.model.generate(**intrare, do_sample=False, temperature=None, top_p=None,
                                         top_k=None, max_new_tokens=self.cfg["max_new_tokens"])
        self._sincronizeaza()
        t2 = time.perf_counter()

        n_intrare = intrare["input_ids"].shape[1]
        noi = iesire[0, n_intrare:]
        _, h, w = intrare["image_grid_thw"][0].tolist()
        ip = self.processor.image_processor
        return {
            "raspuns_brut": self.processor.decode(noi, skip_special_tokens=True),
            "tokeni_intrare": n_intrare,
            "tokeni_vizuali": h * w // ip.merge_size ** 2,
            "tokeni_iesire": len(noi),
            "trunchiat": len(noi) >= self.cfg["max_new_tokens"],
            "imagine_procesata": [w * ip.patch_size, h * ip.patch_size],
            "timp_preprocesare_s": round(t1 - t0, 4),
            "timp_generare_s": round(t2 - t1, 4),
        }

    def mediu(self):
        import accelerate
        import transformers
        t = self.torch
        return {
            "python": platform.python_version(), "torch": t.__version__,
            "transformers": transformers.__version__, "accelerate": accelerate.__version__,
            "gpu": [t.cuda.get_device_name(i) for i in range(t.cuda.device_count())],
            "device_map": {k: str(v) for k, v in getattr(self.model, "hf_device_map", {}).items()},
        }


def commit_git():
    r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=AICI, capture_output=True, text=True)
    return r.stdout.strip() or None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--split", choices=("dev", "test"), required=True)
    p.add_argument("--iesire", type=Path, required=True)
    p.add_argument("--repetari", type=int, default=1)
    p.add_argument("--config", type=Path, default=AICI / "config.json")
    args = p.parse_args()

    if args.split == "test":
        dif = diferente_protocol(args.config)
        if dif is None:
            raise SystemExit("Protocolul nu e inghetat. Intai: python ingheata_protocol.py --motiv ...")
        if dif:
            raise SystemExit("S-au schimbat de la inghetare: " + ", ".join(dif))

    cfg = citeste_json(args.config)
    amp = amprente(args.config)
    sablon = citeste_text(AICI / cfg["prompt"])
    cale_meta = args.iesire.with_suffix(".meta.json")
    args.iesire.parent.mkdir(parents=True, exist_ok=True)

    facute = set()
    if args.iesire.exists():
        # la evaluare conteaza altceva; o reluare cere doar aceleasi intrari si acelasi cod de rulare
        relevante = [k for k in amp if k not in ("reguli_raspuns", "evalueaza.py")]
        vechi = citeste_json(cale_meta)["amprente"]
        dif = [k for k in relevante if vechi[k] != amp[k]]
        if dif:
            raise SystemExit(f"{args.iesire} e facut cu alta versiune ({', '.join(dif)}). Alege alt fisier.")
        linii = args.iesire.read_text(encoding="utf-8").splitlines(keepends=True)
        if linii and not linii[-1].endswith("\n"):      # ultima scriere a fost intrerupta
            linii.pop()
            args.iesire.write_text("".join(linii), encoding="utf-8")
        for linie in linii:
            r = json.loads(linie)
            facute.add((r["id"], r["conditie"], r["repetare"]))

    apeluri = [a for a in plan_apeluri(itemi(args.split), args.repetari)
               if (a[0]["id"], a[1], a[2]) not in facute]
    print(f"{len(apeluri)} apeluri de facut, {len(facute)} deja facute")
    if not apeluri:
        return

    model = Model(cfg)
    if not cale_meta.exists():
        cale_meta.write_text(json.dumps({
            "split": args.split, "config": cfg, "amprente": amp,
            "commit": commit_git(), "mediu": model.mediu()}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")

    # incalzire pe un item din dev, necronometrata
    inc = next(i for i in itemi("dev") if i["id"] == cfg["id_incalzire"])
    model.genereaza(DATASET / inc["image"], construieste_prompt(sablon, inc, "A"))

    with open(args.iesire, "a", encoding="utf-8", newline="\n") as f:
        for n, (item, conditie, rep) in enumerate(apeluri, 1):
            r = model.genereaza(DATASET / item["image"], construieste_prompt(sablon, item, conditie))
            if e_degenerat(r["raspuns_brut"]):
                raise SystemExit(f"{item['id']}/{conditie}: text degenerat {r['raspuns_brut'][:30]!r} "
                                 "(probabil NaN in fp16). Rezultatul nu a fost salvat.")
            f.write(json.dumps({"id": item["id"], "conditie": conditie, "repetare": rep, **r},
                               ensure_ascii=False) + "\n")
            f.flush()
            print(f"[{n}/{len(apeluri)}] {item['id']} {conditie} r{rep}  "
                  f"{r['timp_generare_s']:.1f}s  {r['tokeni_intrare']}+{r['tokeni_iesire']} tokeni",
                  flush=True)


if __name__ == "__main__":
    main()
