import argparse
import logging

from .config import DATABASE_URL, RAW_DIR
from .extract import baixar_tudo
from .pipeline import processar


def main() -> None:
    parser = argparse.ArgumentParser(prog="ans_pipeline", description="Pipeline do IDSS (ANS)")
    parser.add_argument("--sem-download", action="store_true",
                        help="usa os arquivos que já estão em data/raw")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if not args.sem_download:
        baixar_tudo(RAW_DIR)
    processar(DATABASE_URL, RAW_DIR)


if __name__ == "__main__":
    main()
