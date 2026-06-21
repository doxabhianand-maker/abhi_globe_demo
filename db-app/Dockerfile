# DB-backed web microservice image.
# Based on the Red Hat PostgreSQL image because it bundles BOTH python3 and the
# psql client the app uses to talk to the database -- no pip install required.
FROM registry.redhat.io/rhel9/postgresql-15

COPY app.py /app/app.py

EXPOSE 8080

CMD ["python3", "/app/app.py"]
