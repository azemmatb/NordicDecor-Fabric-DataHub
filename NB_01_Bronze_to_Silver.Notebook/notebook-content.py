# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {
# META     "lakehouse": {
# META       "default_lakehouse": "7894c5a0-9e49-42a4-b121-d9ac744c9062",
# META       "default_lakehouse_name": "LH_NordicDecor",
# META       "default_lakehouse_workspace_id": "94f502cb-28ad-4acc-abbd-60c607915159",
# META       "known_lakehouses": [
# META         {
# META           "id": "7894c5a0-9e49-42a4-b121-d9ac744c9062"
# META         }
# META       ]
# META     }
# META   }
# META }

# CELL ********************

# Bronze -> Silver
# Reads the raw CSV drop zone, enforces data types, cleans values and
# writes typed Delta tables. Every column arrives from CSV as a string,
# so typing happens here: Gold and Power BI only ever see clean types.

from pyspark.sql.functions import col, when, lit, coalesce, trim, to_date, regexp_replace

RAW_PATH = "Files/raw_data"
UNKNOWN_PART_ID = "STK-999"  # placeholder part used when a return has no part id

# An unparseable date must become null (and be counted below), never stop the run
spark.conf.set("spark.sql.legacy.timeParserPolicy", "CORRECTED")


def read_raw_csv(file_name):
    return spark.read.format("csv").option("header", "true").load(f"{RAW_PATH}/{file_name}")


def parse_date(column_name):
    # Accept ISO dates and the European dd/MM/yyyy format; anything else becomes null
    return coalesce(
        to_date(trim(col(column_name)), "yyyy-MM-dd"),
        to_date(trim(col(column_name)), "dd/MM/yyyy"),
    )


def parse_amount(column_name):
    # "45,90" and "45.90" both become 45.90
    return regexp_replace(trim(col(column_name)), ",", ".").cast("decimal(10,2)")


# --- Customer returns ----------------------------------------------------
df_returns = (
    read_raw_csv("raw_retours_sav.csv")
    .withColumn("Id_Retour", trim(col("Id_Retour")))
    .withColumn("Magasin", trim(col("Magasin")))
    .withColumn("Date_Retour", parse_date("Date_Retour"))
    .withColumn("ID_Piece", coalesce(trim(col("ID_Piece")), lit(UNKNOWN_PART_ID)))
    .withColumn(
        "Statut",
        when(trim(col("Statut")) == "Inconnu", lit("À vérifier")).otherwise(trim(col("Statut"))),
    )
    # One row per return: deduplicate on the business key, not on every column
    .dropDuplicates(["Id_Retour"])
)

# --- Parts (dimension) ---------------------------------------------------
df_parts = (
    read_raw_csv("dim_pieces.csv")
    .withColumn("ID_Piece", trim(col("ID_Piece")))
    .withColumn("Prix", parse_amount("Prix"))
    .dropDuplicates(["ID_Piece"])
)

# --- Basic quality report --------------------------------------------------
bad_dates = df_returns.filter(col("Date_Retour").isNull()).count()
bad_prices = df_parts.filter(col("Prix").isNull()).count()
print(f"Returns: {df_returns.count()} rows, {bad_dates} without a valid date")
print(f"Parts:   {df_parts.count()} rows, {bad_prices} without a valid price")

# --- Write Silver ------------------------------------------------------------
# overwriteSchema lets the table switch from the old all-string schema to typed columns
(df_returns.write.mode("overwrite").format("delta")
    .option("overwriteSchema", "true").saveAsTable("silver_retours_sav"))
(df_parts.write.mode("overwrite").format("delta")
    .option("overwriteSchema", "true").saveAsTable("silver_dim_pieces"))

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
