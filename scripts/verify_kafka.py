import json
from pathlib import Path
from confluent_kafka.admin import AdminClient


def main():

    print("=" * 60)
    print("NEXUSDATA - KAFKA CONNECTION VERIFICATION")
    print("=" * 60)

    config_path = Path("config/kafka_config.json")

    with config_path.open(encoding="utf-8") as file:
        config = json.load(file)

    admin = AdminClient({
        "bootstrap.servers": config["bootstrap_servers"]
    })

    metadata = admin.list_topics(timeout=15)

    print("\nConnection: SUCCESS")
    print("Bootstrap server:", config["bootstrap_servers"])
    print("Cluster ID:", metadata.cluster_id)
    print("Available brokers:", len(metadata.brokers))

    for broker_id, broker in metadata.brokers.items():
        print(
            "Broker:", broker_id,
            "| Host:", broker.host,
            "| Port:", broker.port
        )

    topic_name = config["transaction_topic"]

    print("\n========== TOPIC VERIFICATION ==========")

    if topic_name not in metadata.topics:
        raise RuntimeError(
            f"Required topic not found: {topic_name}"
        )

    topic = metadata.topics[topic_name]

    if topic.error is not None:
        raise RuntimeError(str(topic.error))

    print("Topic:", topic_name)
    print("Partitions:", len(topic.partitions))

    if len(topic.partitions) != config["partitions"]:
        raise RuntimeError("Unexpected partition count")

    for partition_id, partition in topic.partitions.items():

        print(
            "Partition:", partition_id,
            "| Leader:", partition.leader,
            "| Replicas:", partition.replicas,
            "| ISR:", partition.isrs
        )

        if partition.leader < 0:
            raise RuntimeError("Partition has no leader")

        if len(partition.replicas) != config["replication_factor"]:
            raise RuntimeError("Unexpected replication factor")

        if len(partition.isrs) != config["replication_factor"]:
            raise RuntimeError("Replica is not in sync")

    print("\nSUCCESS: Python and Kafka are connected.")


if __name__ == "__main__":
    main()
