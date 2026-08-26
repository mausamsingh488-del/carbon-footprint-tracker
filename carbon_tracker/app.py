import os
from datetime import datetime

from flask import Flask, session

from config import config_by_name
from database import db, login_manager, csrf


def create_app(env=None):
    env = env or os.environ.get("FLASK_ENV", "development")
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_by_name.get(env, config_by_name["development"]))

    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # --- extensions ---------------------------------------------------
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from models import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # --- blueprints ------------------------------------------------------
    from routes import main, not_found_error, internal_error
    app.register_blueprint(main)

    app.register_error_handler(404, not_found_error)
    app.register_error_handler(500, internal_error)

    # --- template context / globals ---------------------------------------
    @app.context_processor
    def inject_globals():
        return {
            "current_year": datetime.utcnow().year,
            "theme": session.get("theme", "light"),
            "site_name": "Carbon Footprint Tracker",
        }

    # --- CLI: db init / seed -------------------------------------------
    @app.cli.command("init-db")
    def init_db():
        """Create all tables."""
        with app.app_context():
            db.create_all()
        print("Database initialized.")

    @app.cli.command("seed-db")
    def seed_db():
        """Create tables and seed an admin account + sample blog posts."""
        from models import User, BlogPost
        with app.app_context():
            db.create_all()
            if not User.query.filter_by(email="admin@carbontracker.com").first():
                admin = User(name="Site Admin", email="admin@carbontracker.com", is_admin=True)
                admin.set_password("Admin@12345")
                db.session.add(admin)
            if BlogPost.query.count() == 0:
                sample_posts = [
                    BlogPost(
                        title="5 Easy Ways to Cut Your Home Energy Use",
                        slug="cut-home-energy-use",
                        summary="Small changes around the house that add up to real carbon savings.",
                        content="Switching to LED bulbs, sealing drafts, and unplugging idle electronics are "
                                "three of the fastest ways to lower your home's energy footprint. Over a year, "
                                "these habits can meaningfully reduce both your electricity bill and your "
                                "carbon output without any major investment.",
                    ),
                    BlogPost(
                        title="Understanding Your Carbon Footprint",
                        slug="understanding-carbon-footprint",
                        summary="What a carbon footprint actually measures, and why it matters.",
                        content="A carbon footprint totals the greenhouse gases produced directly and "
                                "indirectly by an individual's daily choices — from the electricity that "
                                "powers your home to the food on your plate. Tracking it consistently is the "
                                "first step toward making informed, lower-impact decisions.",
                    ),
                    BlogPost(
                        title="Plant-Based Meals and Their Climate Impact",
                        slug="plant-based-meals-climate-impact",
                        summary="Why diet is one of the biggest levers for reducing personal emissions.",
                        content="Food production, especially meat and dairy, accounts for a significant share "
                                "of global emissions. Shifting even a few meals a week toward plant-based "
                                "options is one of the most effective, low-cost changes most people can make.",
                    ),
                ]
                db.session.add_all(sample_posts)
            db.session.commit()
        print("Database seeded. Admin login: admin@carbontracker.com / Admin@12345")

    return app


app = create_app()

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=app.config.get("DEBUG", True), host="0.0.0.0", port=5000)
