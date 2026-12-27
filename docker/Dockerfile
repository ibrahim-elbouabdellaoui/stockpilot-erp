FROM frappe/erpnext:v16.64.1

USER root
COPY --chown=frappe:frappe . /tmp/stockpilot

USER frappe
WORKDIR /home/frappe/frappe-bench
RUN git init /tmp/stockpilot \
    && git -C /tmp/stockpilot add . \
    && git -C /tmp/stockpilot -c user.name="StockPilot" -c user.email="stockpilot@example.com" commit -m "StockPilot build" \
    && bench get-app --skip-assets /tmp/stockpilot
