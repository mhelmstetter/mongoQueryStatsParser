"""
MongoDB Query Metrics Analyzer - Web Server Module
"""
from flask import Flask, render_template, jsonify


def create_web_server(shapes):
    """Create and configure Flask app with routes"""
    app = Flask(__name__)

    @app.route('/')
    def index():
        return render_template('index.html')

    @app.route('/api/data')
    def get_data():
        rows = []
        for shape_id, shape in shapes.items():
            m = shape["metrics"]
            rows.append({
                "id": shape_id,
                "shapeId": f"Shape {shape_id}",
                "hash": shape["hash"],
                "hashDisplay": shape["hash"][:12] + "...",
                "namespace": shape["namespace"],
                "command": shape["command"],
                "shardCount": shape["shard_count"],
                "execCount": m["execCount"],
                "avgExecMs": m["avgExecMs"],
                "totalExecMs": m["totalExecMs"],
                "docsReturned": m["docsReturned"],
                "keysExamined": m["keysExamined"],
                "docsExamined": m["docsExamined"],
            })
        return jsonify(rows)

    @app.route('/api/shape/<int:shape_id>')
    def get_shape_details(shape_id):
        shape = shapes.get(shape_id)
        if not shape:
            return jsonify({"error": "Shape not found"}), 404
        return jsonify({
            "shapeId": f"Shape {shape_id}",
            "hash": shape["hash"],
            "namespace": shape["namespace"],
            "command": shape["command"],
            "fieldNames": shape["field_names"],
            "shardCount": shape["shard_count"],
            "shardEntries": shape["shard_entries"],
            "metrics": shape["metrics"],
        })

    @app.route('/api/query_details/<hash_val>')
    def get_query_details(hash_val):
        for shape in shapes.values():
            if shape["hash"] == hash_val:
                qs = shape["query_shape"]
                command = qs.get("command", "unknown")
                # Return whichever query structure is present
                query_body = qs.get("filter") if command == "find" else qs.get("pipeline", [])
                return jsonify({
                    "command": command,
                    "namespace": shape["namespace"],
                    "queryBody": query_body,
                    "fullQueryShape": qs,
                })
        return jsonify({"error": "Hash not found"}), 404

    @app.route('/shape/<int:shape_id>')
    def shape_details_page(shape_id):
        return render_template('shape_details.html', shape_id=shape_id)

    @app.route('/query/<hash_val>')
    def query_details_page(hash_val):
        return render_template('query_details.html', hash_val=hash_val)

    return app


def create_templates():
    """Kept for backwards compatibility"""
    pass
