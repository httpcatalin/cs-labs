# Lab 5 - PKI and digital signatures (OpenSSL)

Internal PKI built with OpenSSL: a root CA (RSA 4096 bits, self-signed certificate for 3650 days), user keys (RSA 2048, 3072 or 4096 bits) with certificates for 365 days, revocation through a CRL, and signing and verifying files (RSA + SHA-256).

Needs Python 3 and OpenSSL (the `openssl` command).

Run from this folder:

```
python3 pki.py
```

Menu: 1 create the CA, 2 issue a user key and certificate, 3 revoke a user, 4 sign a file, 5 verify a signature, 6 list the certificates.

All the PKI data is kept in `pki/`, which is not in the repository because it holds private keys. Delete it to start again. A signature is saved next to the file as `<file>.sig`. `document.txt` is a sample file to sign.

Report: `report.pdf`
