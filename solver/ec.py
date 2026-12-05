# Minimal, self-contained EC toolkit over Z/m (m may be prime or composite).
# If a modular inverse fails because gcd(denominator, m) > 1, we raise
# ZeroDivisionFactor carrying the discovered factor -- this is the ECM/Lenstra
# style leak that would break a composite-modulus "curve".
import gmpy2
from gmpy2 import mpz

class ZeroDivisionFactor(Exception):
    def __init__(self, factor):
        self.factor = int(factor)
        super().__init__(f"non-invertible denominator; gcd factor = {self.factor}")

def inv(x, m):
    x = mpz(x) % m
    g = gmpy2.gcd(x, m)
    if g != 1:
        if 1 < g < m:
            raise ZeroDivisionFactor(g)
        raise ZeroDivisionError("x is 0 mod m")
    return int(gmpy2.invert(x, m))

class Curve:
    # y^2 = x^3 + a x + b  (mod m)
    def __init__(self, a, b, m):
        self.a, self.b, self.m = mpz(a), mpz(b), mpz(m)
    def is_on(self, P):
        if P is None: return True
        x, y = mpz(P[0]) % self.m, mpz(P[1]) % self.m
        return (y*y - (x*x*x + self.a*x + self.b)) % self.m == 0
    def neg(self, P):
        if P is None: return None
        return (P[0], int((-mpz(P[1])) % self.m))
    def add(self, P, Q):
        m = self.m
        if P is None: return Q
        if Q is None: return P
        x1,y1 = mpz(P[0])%m, mpz(P[1])%m
        x2,y2 = mpz(Q[0])%m, mpz(Q[1])%m
        if x1==x2 and (y1+y2)%m==0:
            return None
        if x1==x2 and y1==y2:
            if y1==0: return None
            lam = (3*x1*x1 + self.a) * inv(2*y1, m) % m
        else:
            lam = (y2-y1) * inv((x2-x1)%m, m) % m
        x3 = (lam*lam - x1 - x2) % m
        y3 = (lam*(x1-x3) - y1) % m
        return (int(x3), int(y3))
    def mul(self, k, P):
        k = int(k)
        if k < 0:
            return self.mul(-k, self.neg(P))
        R, N = None, P
        while k:
            if k & 1: R = self.add(R, N)
            N = self.add(N, N)
            k >>= 1
        return R

def lift_x(x, a, b, p):
    # return a y with y^2 = x^3+ax+b mod p (p prime), or None
    x = mpz(x) % p
    rhs = (x*x*x + a*x + b) % p
    if rhs == 0: return 0
    if gmpy2.jacobi(rhs, p) != 1: return None
    y = gmpy2.powmod(rhs, (p+1)//4, p) if p % 4 == 3 else tonelli(int(rhs), int(p))
    y = mpz(y)
    if (y*y - rhs) % p != 0: return None
    return int(y)

def tonelli(n, p):
    n %= p
    if n == 0: return 0
    if pow(n,(p-1)//2,p) != 1: return None
    if p % 4 == 3: return pow(n,(p+1)//4,p)
    q = p-1; s=0
    while q%2==0: q//=2; s+=1
    z=2
    while pow(z,(p-1)//2,p)!=p-1: z+=1
    m=s; c=pow(z,q,p); t=pow(n,q,p); r=pow(n,(q+1)//2,p)
    while t!=1:
        i=0; t2=t
        while t2!=1:
            t2=t2*t2%p; i+=1
        bb=pow(c,1<<(m-i-1),p)
        m=i; c=bb*bb%p; t=t*c%p; r=r*bb%p
    return r
