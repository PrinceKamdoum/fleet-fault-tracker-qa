from app import create_app

create_app("faults.db", seed=True).run(debug=True)
