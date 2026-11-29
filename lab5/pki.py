import re
import shlex
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

PKI = Path("pki")
CA = PKI / "ca"
USERS = PKI / "users"
CONFIG = PKI / "openssl.cnf"
CA_KEY = CA / "ca.key"
CA_CERT = CA / "ca.crt"
CRL = CA / "crl.pem"
INDEX = CA / "index.txt"
CA_SUBJECT = "/CN=FAF-242 Root CA"
CA_KEY_BITS = 4096
CA_DAYS = 3650
USER_DAYS = 365
USER_KEY_SIZES = ["2048", "3072", "4096"]
NAME_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,32}")
STATUS = {"V": "valid", "R": "revoked", "E": "expired"}

CONFIG_TEXT = f"""[ ca ]
default_ca = lab_ca

[ lab_ca ]
dir = {CA.as_posix()}
database = $dir/index.txt
new_certs_dir = $dir/newcerts
certificate = $dir/ca.crt
private_key = $dir/ca.key
serial = $dir/serial
crlnumber = $dir/crlnumber
default_md = sha256
default_crl_days = 365
policy = policy_any
unique_subject = no

[ policy_any ]
commonName = supplied

[ req ]
distinguished_name = req_dn

[ req_dn ]

[ v3_ca ]
basicConstraints = critical, CA:true
keyUsage = critical, keyCertSign, cRLSign
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid:always

[ usr_cert ]
basicConstraints = critical, CA:false
keyUsage = critical, digitalSignature, nonRepudiation
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid
"""


def openssl(*args):
    command = ["openssl", *map(str, args)]
    print("$ " + shlex.join(command))
    result = subprocess.run(command, capture_output=True, text=True)
    return result.returncode == 0, (result.stdout + result.stderr).strip()


def must(*args):
    ok, output = openssl(*args)
    if not ok:
        raise RuntimeError(output)
    return output


def step(text):
    print()
    print(text)


def user_files(name):
    folder = USERS / name
    return folder / f"{name}.key", folder / f"{name}.csr", folder / f"{name}.crt"


def signature_path(path):
    return Path(f"{path}.sig")


def parse_date(text):
    return datetime.strptime(text, "%b %d %H:%M:%S %Y %Z")


def format_index_date(text):
    return datetime.strptime(text[:13], "%y%m%d%H%M%SZ").strftime("%Y-%m-%d") if text else ""


def read_index():
    rows = []
    for line in INDEX.read_text().splitlines():
        status, expires, revoked, serial, _, subject = line.split("\t")
        name = subject.split("CN=")[1]
        rows.append((serial, name, STATUS[status], format_index_date(expires), format_index_date(revoked)))
    return rows


def status_of(name):
    for serial, user, status, expires, revoked in read_index():
        if user == name:
            return status
    return None


def show_certificate(cert):
    output = must("x509", "-in", cert, "-noout", "-subject", "-issuer", "-serial", "-dates")
    print(output)
    fields = dict(line.split("=", 1) for line in output.splitlines())
    days = (parse_date(fields["notAfter"]) - parse_date(fields["notBefore"])).days
    text = must("x509", "-in", cert, "-noout", "-text")
    bits = re.search(r"Public-Key: \((\d+) bit\)", text).group(1)
    print(f"Key: RSA {bits} bits, certificate valid for {days} days")


def update_crl():
    must("ca", "-config", CONFIG, "-gencrl", "-out", CRL)


def check_certificate(name):
    ok, output = openssl("verify", "-CAfile", CA_CERT, "-crl_check", "-CRLfile", CRL, user_files(name)[2])
    print(output)
    return ok


def create_ca():
    if CA_CERT.exists():
        print(f"The CA already exists ({CA_CERT}). Delete the '{PKI}' folder to start again.")
        return
    (CA / "newcerts").mkdir(parents=True, exist_ok=True)
    USERS.mkdir(exist_ok=True)
    CONFIG.write_text(CONFIG_TEXT)
    INDEX.write_text("")
    (CA / "serial").write_text("01\n")
    (CA / "crlnumber").write_text("01\n")
    step(f"Step 1: generate the CA private key (RSA, {CA_KEY_BITS} bits)")
    must("genrsa", "-out", CA_KEY, CA_KEY_BITS)
    step(f"Step 2: create the self-signed CA certificate ({CA_DAYS} days)")
    must("req", "-config", CONFIG, "-new", "-x509", "-key", CA_KEY, "-sha256", "-days", CA_DAYS,
         "-subj", CA_SUBJECT, "-extensions", "v3_ca", "-out", CA_CERT)
    step("Step 3: create the certificate revocation list (CRL), empty for now")
    update_crl()
    step("The CA certificate:")
    show_certificate(CA_CERT)


def issue_user():
    name = read_new_user()
    bits = read_option("Key size in bits (2048, 3072, 4096): ", USER_KEY_SIZES)
    key, csr, cert = user_files(name)
    key.parent.mkdir(parents=True)
    step(f"Step 1: generate the private key of {name} (RSA, {bits} bits)")
    must("genrsa", "-out", key, bits)
    step(f"Step 2: create the certificate signing request (CSR) of {name}")
    must("req", "-config", CONFIG, "-new", "-key", key, "-subj", f"/CN={name}", "-out", csr)
    step(f"Step 3: the CA signs the request and issues the certificate ({USER_DAYS} days)")
    must("ca", "-config", CONFIG, "-batch", "-notext", "-days", USER_DAYS, "-extensions", "usr_cert",
         "-in", csr, "-out", cert)
    step(f"The certificate of {name}:")
    show_certificate(cert)


def revoke_user():
    name = read_user()
    if name is None:
        return
    if status_of(name) == "revoked":
        print(f"The certificate of {name} is already revoked.")
        return
    step(f"Step 1: the CA marks the certificate of {name} as revoked")
    must("ca", "-config", CONFIG, "-revoke", user_files(name)[2])
    step("Step 2: the CA publishes a new CRL")
    update_crl()
    print(f"The certificate of {name} is revoked: {name} can no longer sign, and old signatures are rejected.")


def sign_file():
    name = read_user()
    if name is None:
        return
    path = read_file()
    step(f"Step 1: check that the certificate of {name} is valid")
    if not check_certificate(name):
        print(f"{name} cannot sign: the certificate is not valid.")
        return
    step("Step 2: compute the SHA-256 hash of the file")
    print(must("dgst", "-sha256", path))
    step(f"Step 3: sign the hash with the private key of {name}")
    signature = signature_path(path)
    must("dgst", "-sha256", "-sign", user_files(name)[0], "-out", signature, path)
    data = signature.read_bytes()
    print(f"Signature saved to {signature} ({len(data)} bytes): {data[:16].hex()}...")


def verify_signature():
    name = read_user()
    if name is None:
        return
    path = read_file()
    signature = signature_path(path)
    if not signature.exists():
        print(f"There is no signature for this file ({signature}). Sign it first (option 4).")
        return
    step(f"Step 1: check that the certificate of {name} was issued by the CA and is not revoked")
    certificate_ok = check_certificate(name)
    step(f"Step 2: take the public key of {name} from the certificate")
    public_key = USERS / name / f"{name}_public.pem"
    must("x509", "-in", user_files(name)[2], "-noout", "-pubkey", "-out", public_key)
    step("Step 3: compute the SHA-256 hash of the file")
    print(must("dgst", "-sha256", path))
    step("Step 4: check the signature with the public key")
    signature_ok, output = openssl("dgst", "-sha256", "-verify", public_key, "-signature", signature, path)
    print(output.splitlines()[0])
    print()
    if certificate_ok and signature_ok:
        print(f"RESULT: VALID. {path} was signed by {name} and has not been changed.")
    elif not certificate_ok:
        print(f"RESULT: NOT VALID. The certificate of {name} is revoked or not trusted.")
    else:
        print(f"RESULT: NOT VALID. The file was changed after signing, or it was not signed by {name}.")


def list_certificates():
    rows = read_index()
    if not rows:
        print("No user certificates yet. Issue one with option 2.")
        return
    print(f"{'Serial':<8}{'User':<14}{'Status':<10}{'Valid until':<14}Revoked on")
    for serial, name, status, expires, revoked in rows:
        print(f"{serial:<8}{name:<14}{status:<10}{expires:<14}{revoked}")


def read_option(prompt, options):
    while True:
        value = input(prompt).strip()
        if value in options:
            return value
        print(f"Invalid option '{value}'. Allowed options: {', '.join(options)}.")


def read_new_user():
    while True:
        name = input("New user name: ").strip()
        if not NAME_PATTERN.fullmatch(name):
            print(f"Invalid name '{name}'. Use 1-32 letters, digits, '-' or '_'.")
        elif (USERS / name).exists():
            print(f"The user '{name}' already exists.")
        else:
            return name


def read_user():
    users = sorted(folder.name for folder in USERS.iterdir() if user_files(folder.name)[2].exists())
    if not users:
        print("There are no users yet. Issue a certificate first (option 2).")
        return None
    print("Users:", ", ".join(users))
    while True:
        name = input("User: ").strip()
        if name in users:
            return name
        print(f"Unknown user '{name}'. Choose one of: {', '.join(users)}.")


def read_file():
    while True:
        text = input("File: ").strip()
        if Path(text).is_file():
            return Path(text)
        print(f"File '{text}' not found.")


ACTIONS = {
    "1": create_ca,
    "2": issue_user,
    "3": revoke_user,
    "4": sign_file,
    "5": verify_signature,
    "6": list_certificates,
}


def main():
    if shutil.which("openssl") is None:
        print("OpenSSL was not found. Install it and make sure the 'openssl' command works.")
        return
    print("Internal PKI with OpenSSL: CA, user certificates and digital signatures (RSA + SHA-256)")
    while True:
        print()
        print("1 - Create the CA (root key + self-signed certificate)")
        print("2 - Issue a key and a certificate for a user")
        print("3 - Revoke the certificate of a user")
        print("4 - Sign a file")
        print("5 - Verify a signature")
        print("6 - List the user certificates")
        print("0 - Exit")
        option = read_option("Choose: ", ["1", "2", "3", "4", "5", "6", "0"])
        if option == "0":
            break
        if option != "1" and not CA_CERT.exists():
            print("There is no CA yet. Create it first (option 1).")
            continue
        try:
            ACTIONS[option]()
        except RuntimeError as error:
            print("OpenSSL error:")
            print(error.args[0])


if __name__ == "__main__":
    main()
