import sys
from animaface2d.ui.launcher import main

if __name__ == "__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--self-test":
        from smoke import run
        raise SystemExit(run(sys.argv[2]))
    raise SystemExit(main())
