file = If[Length[$ScriptCommandLine] > 1, $ScriptCommandLine[[2]], "message.txt"];
If[! FileExistsQ[file], Print["File '", file, "' not found."]; Exit[1]];
message = ReadByteArray[file];

step[text_] := (Print[]; Print[text])

section[text_] := (Print[]; Print[]; Print["===== ", text, " ====="])

hash[data_] := Hash[data, "SHA"]

verify[data_, {r_, s_}, {p_, g_, y_}] := Module[{h, inRange, left, right},
  h = hash[data];
  inRange = 0 < r < p && 0 < s < p - 1;
  left = PowerMod[g, h, p];
  right = Mod[PowerMod[y, r, p] PowerMod[r, s, p], p];
  Print["hash of the message  h = ", h];
  Print["0 < r < p and 0 < s < p - 1: ", inRange];
  Print["g^h mod p         = ", left];
  Print["y^r * r^s mod p   = ", right];
  inRange && left == right]

p = FromDigits[StringJoin[
   "323170060713110073001535134778251633624880571334890751745884",
   "34139269806834136210002792056362640164685458556357935330816928",
   "82902308057347262527355474246124574102620252791657297286270630",
   "03252634282131457669314142236542209411113486299916574782680342",
   "30553086349050635557712219187890332729569696129743856241741236",
   "23722519734640269185579776797682301462539793305801522685873076",
   "11975324364674758554607150438968449403661304976978128542959586",
   "59597567051283852132784468522925504568272879113720098931873959",
   "14337417583782600027803497319855206060753323412260325468408812",
   "0031105907484281003994966956119696956248629032338072839127039"]];
g = 2;

Print["ElGamal digital signature with SHA-1 (p of 2048 bits, g = 2)"];
Print["Message: ", file, " (", Length[message], " bytes)"];

section["KEY GENERATION"];

step["Step 1: the public parameters p and g (given in the task)"];
Print["p = ", p];
Print["p has ", BitLength[p], " bits, p is prime: ", PrimeQ[p]];
Print["g = ", g];

step["Step 2: choose the private key x at random, 1 < x < p - 1"];
x = RandomInteger[{2, p - 2}];
Print["x = ", x];

step["Step 3: compute the public key y = g^x mod p"];
y = PowerMod[g, x, p];
Print["y = ", y];
Print["Public key: (p, g, y). Private key: x."];

section["SIGNING"];

step["Step 4: compute the SHA-1 hash of the message"];
h = hash[message];
Print["h (hex)     = ", IntegerString[h, 16, 40]];
Print["h (decimal) = ", h];

step["Step 5: choose a random one-time k, 1 < k < p - 1, with gcd(k, p - 1) = 1"];
k = RandomInteger[{2, p - 2}];
While[GCD[k, p - 1] != 1, k = RandomInteger[{2, p - 2}]];
Print["k = ", k];
Print["gcd(k, p - 1) = ", GCD[k, p - 1]];

step["Step 6: compute r = g^k mod p"];
r = PowerMod[g, k, p];
Print["r = ", r];

step["Step 7: compute s = (h - x * r) * k^(-1) mod (p - 1)"];
kInverse = PowerMod[k, -1, p - 1];
Print["k^(-1) mod (p - 1) = ", kInverse];
s = Mod[(h - x r) kInverse, p - 1];
Print["s = ", s];
Print["The signature is the pair (r, s)."];

section["VERIFICATION (only the public key (p, g, y) is used)"];

step["Step 8: check the ranges of r and s, then compare g^h mod p with y^r * r^s mod p"];
Print[If[verify[message, {r, s}, {p, g, y}],
  "RESULT: VALID. The two values are equal, the message was signed with x and was not changed.",
  "RESULT: NOT VALID."]];

step["Step 9: add one character ('!') to the end of the message and verify the same signature again"];
changed = Join[message, StringToByteArray["!"]];
Print[If[verify[changed, {r, s}, {p, g, y}],
  "RESULT: VALID.",
  "RESULT: NOT VALID. The values differ, the message was changed after signing."]];
