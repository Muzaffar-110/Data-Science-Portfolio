// Power Query starter queries for the model documented in MODEL.md.
// Set DataFolder to the absolute extracted local CSV directory. Keep raw source files local.
let
    DataFolder = "C:\Olist\data\raw\",
    ReadCsv = (fileName as text) as table =>
        let
            Csv = Csv.Document(File.Contents(DataFolder & fileName), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
            Headers = Table.PromoteHeaders(Csv, [PromoteAllScalars=true]),
            CleanHeaders = Table.TransformColumnNames(Headers, each Text.Trim(Text.Replace(_, Character.FromNumber(65279), "")))
        in CleanHeaders,

    OrdersRaw = ReadCsv("olist_orders_dataset.csv"),
    CustomersRaw = ReadCsv("olist_customers_dataset.csv"),
    ItemsRaw = ReadCsv("olist_order_items_dataset.csv"),
    PaymentsRaw = ReadCsv("olist_order_payments_dataset.csv"),
    ReviewsRaw = ReadCsv("olist_order_reviews_dataset.csv"),
    ProductsRaw = ReadCsv("olist_products_dataset.csv"),
    SellersRaw = ReadCsv("olist_sellers_dataset.csv"),
    TranslationRaw = ReadCsv("product_category_name_translation.csv"),

    OrdersTyped = Table.TransformColumnTypes(OrdersRaw, {
        {"order_id", type text}, {"customer_id", type text}, {"order_status", type text},
        {"order_purchase_timestamp", type datetime}, {"order_approved_at", type datetime},
        {"order_delivered_carrier_date", type datetime}, {"order_delivered_customer_date", type datetime},
        {"order_estimated_delivery_date", type datetime}
    }, "en-US"),
    CustomersTyped = Table.TransformColumnTypes(CustomersRaw, {{"customer_id", type text}, {"customer_unique_id", type text}, {"customer_state", type text}}, "en-US"),
    OrdersWithCustomer = Table.ExpandTableColumn(
        Table.NestedJoin(OrdersTyped, {"customer_id"}, CustomersTyped, {"customer_id"}, "customer", JoinKind.LeftOuter),
        "customer", {"customer_unique_id", "customer_state"}, {"customer_unique_id", "customer_state"}),
    OrdersWithPurchaseDate = Table.AddColumn(OrdersWithCustomer, "order_purchase_date", each Date.From([order_purchase_timestamp]), type date),
    OrdersWithDeliveryVariance = Table.AddColumn(OrdersWithPurchaseDate, "delivery_variance_days", each
        if [order_delivered_customer_date] = null or [order_estimated_delivery_date] = null then null
        else Duration.TotalDays([order_delivered_customer_date] - [order_estimated_delivery_date]), type number),

    ItemsTyped = Table.TransformColumnTypes(ItemsRaw, {{"order_id", type text}, {"order_item_id", Int64.Type}, {"product_id", type text}, {"seller_id", type text}, {"price", Currency.Type}, {"freight_value", Currency.Type}}, "en-US"),
    PaymentsTyped = Table.TransformColumnTypes(PaymentsRaw, {{"order_id", type text}, {"payment_sequential", Int64.Type}, {"payment_value", Currency.Type}}, "en-US"),
    PaymentsByOrder = Table.Group(PaymentsTyped, {"order_id"}, {{"payment_value_brl", each List.Sum([payment_value]), Currency.Type}, {"payment_rows", each Table.RowCount(_), Int64.Type}}),

    ReviewsTyped = Table.TransformColumnTypes(ReviewsRaw, {{"order_id", type text}, {"review_score", Int64.Type}}, "en-US"),
    ReviewsByOrder = Table.Group(ReviewsTyped, {"order_id"}, {{"mean_review_score", each List.Average([review_score]), type number}, {"review_rows", each Table.RowCount(_), Int64.Type}}),

    ProductsTyped = Table.TransformColumnTypes(ProductsRaw, {{"product_id", type text}, {"product_category_name", type text}}, "en-US"),
    ProductsTranslated = Table.ExpandTableColumn(
        Table.NestedJoin(ProductsTyped, {"product_category_name"}, TranslationRaw, {"product_category_name"}, "translation", JoinKind.LeftOuter),
        "translation", {"product_category_name_english"}, {"product_category_name_english"}),
    SellersTyped = Table.TransformColumnTypes(SellersRaw, {{"seller_id", type text}, {"seller_state", type text}}, "en-US"),

    Output = [
        DimOrder = OrdersWithDeliveryVariance,
        DimCustomer = Table.Distinct(Table.SelectColumns(OrdersWithCustomer, {"customer_unique_id"}), {"customer_unique_id"}),
        FactOrderItems = ItemsTyped,
        FactPayments = PaymentsTyped,
        FactPaymentsByOrder = PaymentsByOrder,
        FactReviews = ReviewsTyped,
        FactReviewsByOrder = ReviewsByOrder,
        DimProduct = ProductsTranslated,
        DimSeller = SellersTyped
    ]
in
    Output
