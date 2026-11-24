"""Dispatch the Linux package's desktop and command-line launchers."""
import sys


def main():
    if sys.argv[1:2] == ["--cli"]:
        from coursegrid_studio.cli import main as cli_main

        return cli_main(sys.argv[2:])

    from launcher import main as desktop_main

    return desktop_main()


if __name__ == "__main__":
    raise SystemExit(main())
