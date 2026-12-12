"""Turn status IDs into labels while sharing repeated work within each batch."""
from speedups_chain import run


def label(status):
    return status.replace("_", " ").capitalize()


if __name__ == "__main__":
    batches = [["order_sent", "order_paid", "order_sent"], [], ["order_sent", "order_paid"]]
    for labels in run(label, batches, max_entries=1):
        print(labels)
