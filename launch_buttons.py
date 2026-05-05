import sys
sys.argv = [sys.argv[0], '-l', 'buttons'] + sys.argv[1:]
from main import main
main()
