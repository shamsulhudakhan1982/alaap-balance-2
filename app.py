import os
from xml.sax.saxutils import escape
import requests
from flask import Flask, Response

app = Flask(__name__)

API_URL = "https://ippbx.alaapcloud.gov.bd/FREESWITCHREST/user/DashBoard/getBalance"


def build_grp2601_idle_xml(partner_id: int, bearer_token: str) -> str:
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    if bearer_token:
        headers["Authorization"] = f"Bearer {bearer_token}"

    resp = requests.post(API_URL, json={"idPartner": partner_id}, headers=headers, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    wallet_bal = float(data.get("wallet", {}).get("balance", 0.0))
    currency = data.get("wallet", {}).get("currency", "BDT")

    tf_min = 0.0
    for pkg in data.get("packages", []):
        if pkg.get("uom") == "TF_min":
            tf_min = float(pkg.get("balance", 0.0))
            break

    line1 = escape(f"Bal:{wallet_bal:.2f} {currency}")
    line2 = escape(f"Min:{tf_min:.1f}m")

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<Screens>
  <Screen model="GRP2601,GRP2602" width="132" height="48">
    <IdleScreen>
      <ShowStatusLine>false</ShowStatusLine>
      <DisplayElement>
        <DisplayString halign="left" width="128" height="14" font="default">
          <DisplayStr>{line1}</DisplayStr>
          <X>2</X>
          <Y>2</Y>
        </DisplayString>
        <DisplayString halign="left" width="128" height="14" font="default">
          <DisplayStr>{line2}</DisplayStr>
          <X>2</X>
          <Y>18</Y>
        </DisplayString>
      </DisplayElement>
    </IdleScreen>
  </Screen>
</Screens>
"""


@app.route("/grp2601p/alaap.xml", methods=["GET"])
def alaap_primary_xml():
    try:
        xml_body = build_grp2601_idle_xml(
            partner_id=int(os.getenv("ALAAP_PARTNER_ID", "1689")),
            bearer_token=os.getenv("ALAAP_BEARER_TOKEN", ""),
        )
    except Exception as exc:
        err_msg = escape(str(exc)[:24])
        xml_body = f"""<?xml version="1.0" encoding="UTF-8"?>
<Screens>
  <Screen model="GRP2601,GRP2602" width="132" height="48">
    <IdleScreen>
      <ShowStatusLine>false</ShowStatusLine>
      <DisplayElement>
        <DisplayString halign="left" width="128" height="14" font="default">
          <DisplayStr>Alaap Err</DisplayStr>
          <X>2</X>
          <Y>2</Y>
        </DisplayString>
        <DisplayString halign="left" width="128" height="14" font="default">
          <DisplayStr>{err_msg}</DisplayStr>
          <X>2</X>
          <Y>18</Y>
        </DisplayString>
      </DisplayElement>
    </IdleScreen>
  </Screen>
</Screens>
"""
    return Response(xml_body, mimetype="application/xml; charset=utf-8")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))
