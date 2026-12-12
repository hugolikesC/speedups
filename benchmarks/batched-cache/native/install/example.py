"""Turn status IDs into labels while sharing repeated work within each batch."""
import argparse


def label(status):
    return status.replace("_", " ").capitalize()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--method", choices=("chain", "trim"), default="chain")
    if parser.parse_args().method == "trim":
        from speedups_trim import run
    else:
        from speedups_chain import run

    batches = [["order_sent", "order_paid", "order_sent"], [], ["order_sent", "order_paid"]]
    for labels in run(label, batches, max_entries=1):
        print(labels)
