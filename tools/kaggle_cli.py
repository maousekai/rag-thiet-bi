"""Gọi Kaggle CLI qua kho chứng chỉ của hệ điều hành."""

import sys

import truststore


def main():
    truststore.inject_into_ssl()
    from kaggle.cli import main as run

    sys.argv[0] = "kaggle"
    run()


if __name__ == "__main__":
    main()
