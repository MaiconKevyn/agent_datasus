"""Full Portuguese CID-10 labels, from the pinned DATASUS V2008 distribution."""
import argparse
import csv
import hashlib
import re
import unicodedata
from io import BytesIO, TextIOWrapper
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen
from zipfile import ZipFile

SOURCE = "http://www2.datasus.gov.br/cid10/V2008/downloads/CID10CSV.zip"
DIGEST = "84f23809275575f751255048064bbb244b0de33fd5987ab98df0f98e5f5d2c95"
ARCHIVE = Path(__file__).resolve().parent / "data" / "CID10CSV.zip"


def parse_official(data):
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("O pacote CID10CSV diverge da distribuição DATASUS V2008 verificada.")
    names = {}
    with ZipFile(BytesIO(data)) as archive:
        for table, key in (("CATEGORIAS", "CAT"), ("SUBCATEGORIAS", "SUBCAT")):
            with archive.open(f"CID-10-{table}.CSV") as file:
                for row in csv.DictReader(TextIOWrapper(file, encoding="latin-1"), delimiter=";"):
                    names[row[key]] = row["DESCRICAO"].strip()
    return names


class DiagnosisNames:
    def __init__(self, official, local):
        self.official = official
        self.local = local

        self.by_name = {}
        for dictionary in (official, local):
            for code, name in dictionary.items():
                if name:
                    self.by_name.setdefault(self.normalize(name), set()).add(code)
        # Only attach synonyms to a diagnosis confirmed by its full dictionary title.
        aliases = {"Acidente vascular cerebral, não especificado como hemorrágico ou isquêmico":
                   ("acidente vascular cerebral inespecífico", "AVC inespecífico", "AVC não especificado")}
        for name, synonyms in aliases.items():
            for synonym in synonyms:
                self.by_name.setdefault(self.normalize(synonym), set()).update(self.resolve(name))
        self.max_words = {}
        for name, codes in self.by_name.items():
            words = name.split()
            if words and codes:
                self.max_words[words[0]] = max(len(words), self.max_words.get(words[0], 0))

    @staticmethod
    def normalize(name):
        text = unicodedata.normalize("NFKD", name.casefold())
        return " ".join(re.findall(r"[^\W_]+", "".join(c for c in text if not unicodedata.combining(c))))

    def resolve(self, name):
        return self.by_name.get(self.normalize(name), set())

    def mentions(self, question):
        """Find the longest exact dictionary phrase at each word boundary."""
        words = self.normalize(question).split()
        matches = {}
        start = 0
        while start < len(words):
            end = min(len(words), start + self.max_words.get(words[start], 0))
            while end > start:
                phrase = " ".join(words[start:end])
                if codes := self.by_name.get(phrase):
                    matches[phrase] = sorted(codes)
                    break
                end -= 1
            start = max(start + 1, end)
        return matches

    def lookup(self, code):
        key = str(code or "").upper().replace(".", "").strip()
        if name := self.official.get(key):
            return {"nome": name, "fonte": "DATASUS CID-10 V2008"}
        if name := self.local.get(key):
            return {"nome": name, "fonte": "cid.DESCRICAO (cadastro local abreviado)"}
        return {"nome": "Descrição indisponível", "fonte": "Sem correspondência"}


def load(db):
    official = parse_official(ARCHIVE.read_bytes()) if ARCHIVE.exists() else {}
    return DiagnosisNames(official, dict(db.execute("SELECT CID, DESCRICAO FROM cid").fetchall()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arquivo", type=Path, help="Instalar de uma cópia do ZIP oficial.")
    args = parser.parse_args()
    if args.arquivo:
        data = args.arquivo.read_bytes()
    elif ARCHIVE.exists():
        data = ARCHIVE.read_bytes()
    else:
        with urlopen(SOURCE, timeout=20) as response:
            data = response.read(2_000_000)
    names = parse_official(data)
    ARCHIVE.parent.mkdir(exist_ok=True)
    with NamedTemporaryFile(dir=ARCHIVE.parent, delete=False) as tmp:
        tmp.write(data)
    Path(tmp.name).replace(ARCHIVE)
    print(f"Dicionário DATASUS V2008 instalado. {len(names)} códigos com descrição.")
