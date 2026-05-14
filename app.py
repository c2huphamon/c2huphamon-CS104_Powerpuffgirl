from flask import Flask, render_template, request, redirect, url_for, abort
import sqlite3
import os

app = Flask(__name__)

DATABASE = "database.db"

TABLES = {
    "Booking": {
        "title": "Booking Management",
        "pk": "Book_id"
    },
    "Buildings": {
        "title": "Building / Room Management",
        "pk": "Room_id"
    },
    "Customer": {
        "title": "Customer Management",
        "pk": "Cus_id"
    },
    "Equipments": {
        "title": "Equipment Management",
        "pk": "Equipment_id"
    },
    "Staff": {
        "title": "Staff Management",
        "pk": "Staff_id"
    }
}


def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def get_columns(table_name):
    conn = get_db_connection()
    columns_info = conn.execute(f'PRAGMA table_info("{table_name}")').fetchall()
    conn.close()

    columns = []
    for col in columns_info:
        columns.append({
            "name": col["name"],
            "type": col["type"]
        })

    return columns


def check_table(table_name):
    if table_name not in TABLES:
        abort(404)


@app.route("/")
def home():
    conn = get_db_connection()

    table_data = []

    for table_name, info in TABLES.items():
        try:
            count = conn.execute(
                f'SELECT COUNT(*) AS total FROM "{table_name}"'
            ).fetchone()["total"]
        except:
            count = 0

        table_data.append({
            "name": table_name,
            "title": info["title"],
            "count": count
        })

    conn.close()

    return render_template(
        "dashboard.html",
        tables=TABLES.keys(),
        table_data=table_data
    )


@app.route("/table/<table_name>")
def view_table(table_name):
    check_table(table_name)

    search = request.args.get("search", "").strip()
    columns = get_columns(table_name)

    conn = get_db_connection()

    if search:
        search_conditions = []
        params = []

        for col in columns:
            search_conditions.append(f'"{col["name"]}" LIKE ?')
            params.append(f"%{search}%")

        query = f'SELECT * FROM "{table_name}" WHERE ' + " OR ".join(search_conditions)
        rows = conn.execute(query, params).fetchall()
    else:
        rows = conn.execute(f'SELECT * FROM "{table_name}"').fetchall()

    conn.close()

    return render_template(
        "table.html",
        tables=TABLES.keys(),
        table_name=table_name,
        table_title=TABLES[table_name]["title"],
        columns=columns,
        rows=rows,
        pk=TABLES[table_name]["pk"],
        search=search
    )


@app.route("/table/<table_name>/add", methods=["GET", "POST"])
def add_record(table_name):
    check_table(table_name)

    columns = get_columns(table_name)
    form_columns = [col for col in columns if col["type"].upper() != "BLOB"]

    if request.method == "POST":
        column_names = []
        values = []

        for col in form_columns:
            col_name = col["name"]
            column_names.append(col_name)
            values.append(request.form.get(col_name))

        placeholders = ", ".join(["?"] * len(column_names))
        column_sql = ", ".join([f'"{c}"' for c in column_names])

        conn = get_db_connection()
        conn.execute(
            f'INSERT INTO "{table_name}" ({column_sql}) VALUES ({placeholders})',
            values
        )
        conn.commit()
        conn.close()

        return redirect(url_for("view_table", table_name=table_name))

    return render_template(
        "form.html",
        tables=TABLES.keys(),
        table_name=table_name,
        form_title=f"Add New Record - {table_name}",
        columns=form_columns,
        record=None,
        pk=TABLES[table_name]["pk"],
        mode="add"
    )


@app.route("/table/<table_name>/edit/<record_id>", methods=["GET", "POST"])
def edit_record(table_name, record_id):
    check_table(table_name)

    pk = TABLES[table_name]["pk"]
    columns = get_columns(table_name)
    form_columns = [col for col in columns if col["type"].upper() != "BLOB"]

    conn = get_db_connection()
    record = conn.execute(
        f'SELECT * FROM "{table_name}" WHERE "{pk}" = ?',
        (record_id,)
    ).fetchone()

    if record is None:
        conn.close()
        return "Record not found"

    if request.method == "POST":
        set_parts = []
        values = []

        for col in form_columns:
            col_name = col["name"]

            if col_name == pk:
                continue

            set_parts.append(f'"{col_name}" = ?')
            values.append(request.form.get(col_name))

        values.append(record_id)

        update_sql = f'UPDATE "{table_name}" SET {", ".join(set_parts)} WHERE "{pk}" = ?'

        conn.execute(update_sql, values)
        conn.commit()
        conn.close()

        return redirect(url_for("view_table", table_name=table_name))

    conn.close()

    return render_template(
        "form.html",
        tables=TABLES.keys(),
        table_name=table_name,
        form_title=f"Edit Record - {table_name}",
        columns=form_columns,
        record=record,
        pk=pk,
        mode="edit"
    )


@app.route("/table/<table_name>/delete/<record_id>")
def delete_record(table_name, record_id):
    check_table(table_name)

    pk = TABLES[table_name]["pk"]

    conn = get_db_connection()
    conn.execute(
        f'DELETE FROM "{table_name}" WHERE "{pk}" = ?',
        (record_id,)
    )
    conn.commit()
    conn.close()

    return redirect(url_for("view_table", table_name=table_name))


if __name__ == "__main__":
    if not os.path.exists(DATABASE):
        print("Database file not found.")
        print("Please check your database file name.")
    else:
        app.run(debug=True)