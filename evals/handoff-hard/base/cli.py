import argparse


def count_lines(text):
    return len(text.split("\n"))


def count_words(text):
    return len(text.split())


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("path")
    a = p.parse_args(argv)
    text = open(a.path, newline="").read()
    print(f"{count_lines(text)} lines, {count_words(text)} words")


if __name__ == "__main__":
    main()
