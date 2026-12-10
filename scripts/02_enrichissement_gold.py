# Copy of the Fabric notebook code. `spark` is the session the notebook provides.

# Silver -> Gold
# Enriches each return with its part details and computes the business
# metric: the cash blocked in returns that are not settled yet.

from pyspark.sql.functions import col, when, lit

OPEN_STATUSES = ["En attente", "En cours"]  # returns whose money is still blocked

df_returns = spark.read.table("silver_retours_sav")
df_parts = spark.read.table("silver_dim_pieces")

# Left join: keep every return, even when its part is missing from the catalogue
df_gold = (
    df_returns.join(df_parts, "ID_Piece", "left")
    .withColumn(
        "Valeur_Bloquee",
        when(col("Statut").isin(OPEN_STATUSES), col("Prix")).otherwise(lit(0)).cast("decimal(10,2)"),
    )
)

# Returns whose part has no price cannot be valued: report them instead of hiding them
unpriced = df_gold.filter(col("Statut").isin(OPEN_STATUSES) & col("Prix").isNull()).count()
print(f"Gold: {df_gold.count()} returns, {unpriced} open returns without a known price")

# No partitionBy: with a small table, one partition per store only creates
# many tiny files. Direct Lake and V-Order work best on a few compact files.
(df_gold.write.mode("overwrite").format("delta")
    .option("overwriteSchema", "true").saveAsTable("gold_retours_valorises"))
