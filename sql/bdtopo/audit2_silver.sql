SELECT
    COUNT(*) AS nb_tables,
    SUM(nb_lignes) AS total_lignes,
    SUM(geometries_nulles) AS geometries_nulles,
    SUM(geometries_invalides) AS geometries_invalides,
    SUM(geometries_2d) AS geometries_2d,
    SUM(geometries_3d) AS geometries_3d,
    SUM(geometries_4d) AS geometries_4d,
    SUM(srid_2154) AS geometries_srid_2154
FROM tmp_audit_bdtopo_silver;