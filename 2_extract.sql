WITH deduped AS (
    SELECT o.*,
           ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY order_date) AS rn
    FROM fact_orders AS o
)
SELECT d.order_id,
       d.order_date,
       d.region,
       p.category,
       d.gross_sales,
       d.discount,
       d.shipping_fee,
       d.shipping_cost,
       d.quantity * p.unit_cost     AS product_cost,
       COALESCE(r.return_loss, 0)   AS return_loss
FROM deduped AS d
JOIN dim_product AS p       ON p.product_id = d.product_id
LEFT JOIN fact_returns AS r ON r.order_id = d.order_id
WHERE d.rn = 1;
