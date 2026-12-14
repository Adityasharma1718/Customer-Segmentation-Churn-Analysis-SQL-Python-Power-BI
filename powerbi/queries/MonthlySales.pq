let
    Source = Csv.Document(File.Contents(BaseFolder & "/data/processed/monthly_sales.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {
        {"year_month", type text},
        {"country", type text},
        {"revenue", Currency.Type},
        {"orders", Int64.Type},
        {"active_customers", Int64.Type}
    }, "en-US")
in
    Typed
