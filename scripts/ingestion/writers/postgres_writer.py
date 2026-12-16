from __future__ import annotations

from typing import Any, Sequence

from psycopg import sql


class PostgresWriter:
    """Writer PostgreSQL/PostGIS pour les tables Silver.

    Le writer construit des INSERT paramétrés et exécute les lots sur le curseur
    fourni par l'appelant. Il ne crée ni connexion ni transaction : leur cycle
    de vie reste sous le contrôle de l'orchestrateur d'ingestion.
    """

    def build_insert_query(
        self,
        layer_config: dict[str, Any],
    ) -> tuple[sql.Composed, list[str]]:
        columns_config = layer_config["columns"]
        insert_columns = [
            name
            for name, definition in columns_config.items()
            if definition.get("generation") != "identity"
            and definition.get("default") is None
        ]
        if not insert_columns:
            raise ValueError(
                f"Aucune colonne à insérer pour {layer_config.get('layer_name')!r}."
            )

        schema = layer_config.get("schema")
        table_name = layer_config.get("table_name")
        if not isinstance(schema, str) or not schema.strip():
            raise ValueError("Schéma PostgreSQL Silver absent ou invalide.")
        if not isinstance(table_name, str) or not table_name.strip():
            raise ValueError("Nom de table PostgreSQL Silver absent ou invalide.")

        placeholders = []
        for column_name in insert_columns:
            definition = columns_config[column_name]
            if definition.get("source") == "geometry":
                srid = layer_config.get("source_srid")
                if isinstance(srid, bool) or not isinstance(srid, int) or srid <= 0:
                    raise ValueError(
                        f"SRID source invalide pour la colonne géométrique {column_name!r}."
                    )
                encoding = layer_config.get("geometry_encoding", "geojson")
                if encoding == "wkb":
                    placeholders.append(
                        sql.SQL("ST_GeomFromWKB(%s, {})").format(sql.Literal(srid))
                    )
                elif encoding == "geojson":
                    placeholders.append(
                        sql.SQL("ST_SetSRID(ST_GeomFromGeoJSON(%s), {})").format(
                            sql.Literal(srid)
                        )
                    )
                else:
                    raise ValueError(
                        f"Encodage géométrique non supporté : {encoding!r}."
                    )
            else:
                placeholders.append(sql.Placeholder())

        query = sql.SQL("INSERT INTO {}.{} ({}) VALUES ({})").format(
            sql.Identifier(schema),
            sql.Identifier(table_name),
            sql.SQL(", ").join(sql.Identifier(name) for name in insert_columns),
            sql.SQL(", ").join(placeholders),
        )
        return query, insert_columns

    def write_batch(
        self,
        cursor: Any,
        query: sql.Composable,
        rows: Sequence[tuple[Any, ...]],
    ) -> int:
        if cursor is None:
            raise ValueError("Un curseur PostgreSQL est obligatoire pour écrire.")
        if query is None:
            raise ValueError("La requête INSERT est obligatoire pour écrire.")
        if not rows:
            return 0
        cursor.executemany(query, rows)
        return len(rows)
