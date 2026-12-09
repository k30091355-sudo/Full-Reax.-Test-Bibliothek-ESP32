# Sammlung typischer Anfänger-Fehler für die Fehler-Hilfe (tests/test_hilfe.py).
# Jeder Fall wird ausgeführt; die Fehlermeldung muss eine passende Erklärung bekommen.
# Die echten MicroPython-Meldungen dazu stehen in micropython_fehler.tsv.
KORPUS = r'''
x = undefiniert + 1
#---
def f(a, b): pass
f(1)
#---
def f(a): pass
f(1, 2)
#---
def f(): pass
f(1)
#---
def f(a): pass
f(b=2)
#---
print("a" + 5)
#---
print(5 + "a")
#---
x = None
x + 1
#---
x = None
x.append(1)
#---
x = None
x[0]
#---
x = None
len(x)
#---
for i in None: pass
#---
for i in 5: pass
#---
x = 5
x()
#---
x = "abc"
x[0] = "b"
#---
t = (1, 2)
t[0] = 3
#---
x = 5
x[0]
#---
len(5)
#---
int("abc")
#---
int("3.5")
#---
float("x")
#---
int(None)
#---
a, b = [1, 2, 3]
#---
a, b, c = [1, 2]
#---
import math
math.sqrt(-1)
#---
1 / 0
#---
1 // 0
#---
5 % 0
#---
[1, 2][5]
#---
"abc"[10]
#---
[].pop()
#---
{}["x"]
#---
d = {"a": 1}
d["b"]
#---
d = {}
d[1]
#---
import gibtsnicht
#---
from math import gibtsnicht
#---
import time
time.sleep_mss(1)
#---
"abc".foo()
#---
[1].add(2)
#---
x = 5
x.value()
#---
class A: pass
A().b
#---
def f():
    f()
f()
#---
def f():
    x += 1
x = 0
f()
#---
def f():
    print(y)
    y = 1
f()
#---
raise KeyboardInterrupt
#---
raise MemoryError
#---
raise OSError(2)
#---
raise OSError(19)
#---
raise OSError(110)
#---
raise OSError(116)
#---
raise OSError(5)
#---
raise OSError(28)
#---
raise OSError(12)
#---
raise OSError(13)
#---
raise OSError(17)
#---
raise OSError(21)
#---
raise OSError(22)
#---
raise OSError(113)
#---
raise OSError(118)
#---
raise OSError(-202)
#---
open("gibtsnicht.txt")
#---
assert 1 == 2
#---
assert 1 == 2, "Wert falsch"
#---
raise NotImplementedError
#---
raise RuntimeError("irgendwas")
#---
raise StopIteration
#---
next(iter([]))
#---
raise SystemExit
#---
raise ValueError("eigene Meldung")
#---
raise Exception("eigene Meldung")
#---
raise IndexError
#---
x = [1, 2]
x.remove(5)
#---
[1, 2].index(5)
#---
"abc".index("z")
#---
chr(-1)
#---
range(1, 2, 0)
#---
round("x")
#---
abs("x")
#---
max([])
#---
min([])
#---
sum(["a"])
#---
sorted([1, "a"])
#---
1 < "a"
#---
None > 1
#---
"a" * "b"
#---
[1] - [1]
#---
{1, 2}[0]
#---
hash([1])
#---
{[1]: 2}
#---
s = set(); s.add([1])
#---
"x" in 5
#---
x = "%d" % "a"
#---
"{} {}".format(1)
#---
"{a}".format(b=1)
#---
"{0}".format()
#---
f"{undefiniert}"
#---
int("1", 99)
#---
bytes("abc")
#---
"abc".encode().decode("xyz")
#---
b"\xff".decode()
#---
list(1)
#---
dict(1)
#---
x = 10 ** 10000
int(x).to_bytes(2, "big")
#---
import struct
struct.pack("B", 300)
#---
getattr(5, "x")
#---
setattr(5, "x", 1)
#---
del undefiniert
#---
x = [1]
del x[5]
#---
iter(5)
#---
class A:
    def f(self, a): pass
A().f()
#---
class A:
    def f(a): pass
A().f(1)
#---
class A:
    def __init__(self, x): pass
A()
#---
super().x
#---
global_var
#---
eval("1 +")
#---
exec("x = = 1")
#---
exec("if True\n    pass")
#---
exec("def f():\nreturn 1")
#---
exec("x = (1, 2")
#---
exec("print('a)")
#---
exec("break")
#---
exec("return 1")
#---
exec("    x = 1")
#---
exec("x = 1\n  y = 2")
#---
exec("def f():\n    x = 1\n    global x")
#---
exec("1 = x")
#---
exec("if x = 1:\n    pass")
#---
exec("x == 1 && y")
#---
exec("else:\n    pass")
#---
exec("print 'a'")
#---
exec("def f(a=1, b): pass")
#---
exec("f(a=1, 2)")
#---
exec("x = 08")
#---
exec("continue")
#---
exec("lambda: yield")
#---
exec("x = [1, 2,, 3]")
#---
exec("import")
#---
exec("for i in range(3) print(i)")
#---
exec("while True print(1)")
#---
exec("x = 'abc\ndef'")
#---
exec("nonlocal x")
#---
import machine
machine.Pin(99)
#---
import machine
machine.Pin(4, 5, 6, 7, 8, 9)
#---
import machine
machine.PWM(machine.Pin(4), freq=-1)
#---
import machine
machine.I2C(0, scl=machine.Pin(22), sda=machine.Pin(21), freq=0)
#---
import machine
machine.ADC(machine.Pin(4)).read_u16()
'''
FAELLE = [f.strip("\n") for f in KORPUS.split("#---")]
