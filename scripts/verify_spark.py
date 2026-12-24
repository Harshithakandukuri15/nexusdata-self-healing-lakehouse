from pyspark.sql import SparkSession
from pyspark.sql import functions as F


def main():

    spark = (
        SparkSession.builder
        .appName("NexusData-Spark-Verification")
        .master("local[2]")
        .config("spark.driver.memory", "1g")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.ui.enabled", "false")
        .getOrCreate()
    )

    try:

        spark.sparkContext.setLogLevel("ERROR")

        print("=" * 60)
        print("NEXUSDATA - PYSPARK VERIFICATION")
        print("=" * 60)

        print("Spark version:", spark.version)
        print("Execution mode:", spark.sparkContext.master)
        print("Application:", spark.sparkContext.appName)
        print("Parallelism:", spark.sparkContext.defaultParallelism)

        df = spark.range(1, 10001)

        print("\n========== SAMPLE DATA ==========")

        df.show(5)

        print("\n========== PROCESSING RESULTS ==========")

        result = df.agg(
            F.count("id").alias("total_records"),
            F.sum("id").alias("total_sum"),
            F.avg("id").alias("average"),
            F.min("id").alias("minimum"),
            F.max("id").alias("maximum")
        ).first()

        for key, value in result.asDict().items():
            print(f"{key}: {value}")

        assert result["total_records"] == 10000
        assert result["total_sum"] == 50005000

        print("\nSUCCESS: PySpark processing verified.")

    finally:

        spark.stop()


if __name__ == "__main__":
    main()
