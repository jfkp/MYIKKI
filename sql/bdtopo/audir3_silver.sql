SELECT
    f_table_name,
    f_geometry_column,
    type,
    coord_dimension,
    srid
FROM geometry_columns
WHERE f_table_schema = 'silver'
  AND f_table_name LIKE 'bdt\_%' ESCAPE '\'
ORDER BY f_table_name;