let
    Source = Csv.Document(File.Contents(BaseFolder & "/data/processed/churn_sensitivity.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {
        {"threshold_days", Int64.Type},
        {"churned_customers", Int64.Type},
        {"total_customers", Int64.Type},
        {"churn_rate", type number}
    }, "en-US")
in
    Typed
