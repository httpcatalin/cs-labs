# Lab 6 - Hash functions and digital signatures

RSA and ElGamal digital signatures of the message from Lab 2 (`message.txt`, a copy of `lab2/plaintext.txt`), written in the Wolfram Language. Variant 7: i = (7 mod 24) + 1 = 8.

| Task | Signature | Hash | Parameters |
|---|---|---|---|
| 2 | RSA | SHA-224 | n of 3072 bits, generated |
| 3 | ElGamal | SHA-1 | p of 2048 bits and g = 2, given in the task |

Needs the Wolfram Engine (free, activated with a Wolfram ID) or Wolfram Mathematica. Run from this folder:

```
wolframscript -file rsa_signature.wl
wolframscript -file elgamal_signature.wl
```

Another file can be signed by giving its name as an argument, for example `wolframscript -file rsa_signature.wl other.txt`.

Each script generates the keys, signs the message, verifies the signature with the public key, and verifies it again for the message with one character added. The keys are random, so every run prints new values.

The report is in `report.pdf`.
