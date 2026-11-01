import hashlib


def file_sha256(path):
    with open(path, "rb") as file:
        digest = hashlib.file_digest(file, "sha256")

    return digest.hexdigest()


if __name__ == "__main__":
    csv_path = "tests/fixtures/phase1/transactions.csv"

    first = file_sha256(csv_path)
    second = file_sha256(csv_path)

    print("First:", first)
    print("Second:", second)
    print("Same checksum:", first == second)
