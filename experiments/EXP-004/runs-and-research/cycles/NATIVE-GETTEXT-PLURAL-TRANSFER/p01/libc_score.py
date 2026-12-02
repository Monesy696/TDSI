"""Separate native message validation; no learner, catalog evaluator or text in output."""
import ctypes as C,hashlib,json,locale,sys
locale.setlocale(locale.LC_ALL,"")
lib=C.CDLL(None)
lib.bindtextdomain.argtypes=[C.c_char_p,C.c_char_p];lib.bindtextdomain.restype=C.c_char_p
lib.bind_textdomain_codeset.argtypes=[C.c_char_p,C.c_char_p];lib.bind_textdomain_codeset.restype=C.c_char_p
lib.dngettext.argtypes=[C.c_char_p,C.c_char_p,C.c_char_p,C.c_ulong];lib.dngettext.restype=C.c_char_p
base=b"glib20"
lib.bindtextdomain(base,b"/usr/share/locale");lib.bind_textdomain_codeset(base,b"UTF-8")
q=json.load(sys.stdin)
print(json.dumps([hashlib.sha256(lib.dngettext(base,q["sing"].encode(),q["plur"].encode(),i)).hexdigest() for i in q["n"]]))
