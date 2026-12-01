file = If[Length[$ScriptCommandLine] > 1, $ScriptCommandLine[[2]], "message.txt"];
If[! FileExistsQ[file], Print["File '", file, "' not found."]; Exit[1]];
message = ReadByteArray[file];

step[text_] := (Print[]; Print[text])

section[text_] := (Print[]; Print[]; Print["===== ", text, " ====="])

randomPrime[e_] := Module[{prime},
  prime = RandomPrime[{3*2^1534, 2^1536 - 1}];
  While[GCD[e, prime - 1] != 1, prime = RandomPrime[{3*2^1534, 2^1536 - 1}]];
  prime]

hash[data_] := Hash[data, "SHA224"]

verify[data_, s_, {n_, e_}] := Module[{h, recovered},
  h = hash[data];
  recovered = PowerMod[s, e, n];
  Print["hash of the message      h = ", h];
  Print["hash from the signature  s^e mod n = ", recovered];
  h == recovered]

Print["RSA digital signature with SHA-224 (n of 3072 bits)"];
Print["Message: ", file, " (", Length[message], " bytes)"];

section["KEY GENERATION"];

step["Step 1: choose the public exponent e"];
e = 65537;
Print["e = ", e];

step["Step 2: generate two random 1536-bit primes p and q with gcd(e, p - 1) = gcd(e, q - 1) = 1"];
p = randomPrime[e];
q = randomPrime[e];
Print["p = ", p];
Print["q = ", q];
Print["p has ", BitLength[p], " bits, q has ", BitLength[q], " bits"];

step["Step 3: compute the modulus n = p * q"];
n = p q;
Print["n = ", n];
Print["n has ", BitLength[n], " bits"];

step["Step 4: compute Euler's function phi(n) = (p - 1)(q - 1)"];
phi = (p - 1) (q - 1);
Print["phi = ", phi];
Print["gcd(e, phi) = ", GCD[e, phi]];

step["Step 5: compute the private exponent d = e^(-1) mod phi(n)"];
d = PowerMod[e, -1, phi];
Print["d = ", d];
Print["check: e * d mod phi = ", Mod[e d, phi]];
Print["Public key: (n, e). Private key: d."];

section["SIGNING"];

step["Step 6: compute the SHA-224 hash of the message"];
h = hash[message];
Print["h (hex)     = ", IntegerString[h, 16, 56]];
Print["h (decimal) = ", h];

step["Step 7: sign the hash with the private key: s = h^d mod n"];
s = PowerMod[h, d, n];
Print["s = ", s];

section["VERIFICATION (only the public key (n, e) is used)"];

step["Step 8: hash the received message and compare it with s^e mod n"];
Print[If[verify[message, s, {n, e}],
  "RESULT: VALID. The two hashes are equal, the message was signed with d and was not changed.",
  "RESULT: NOT VALID."]];

step["Step 9: add one character ('!') to the end of the message and verify the same signature again"];
changed = Join[message, StringToByteArray["!"]];
Print[If[verify[changed, s, {n, e}],
  "RESULT: VALID.",
  "RESULT: NOT VALID. The hashes differ, the message was changed after signing."]];
