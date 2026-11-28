"""Unit tests for deterministic Textract parser in src/extractor.py."""

from decimal import Decimal

from extractor import extract_bill_fields, merge_extracted_pages


def _line(text, confidence=99.0, top=0.0, left=0.0):
    return {
        "BlockType": "LINE",
        "Confidence": confidence,
        "Text": text,
        "Geometry": {"BoundingBox": {"Top": top, "Left": left}},
    }


def test_extract_standard_sample_lines_high_confidence():
    resp = {
        "Blocks": [
            _line("SAMPLE - FICTIONAL TEST IMAGE", 97.9, top=0.05),
            _line("Bharat Power Distribution Ltd. (Sample)", 99.7, top=0.15),
            _line("Period Start: 2026-10-01  Period End: 2026-10-31", 99.7, top=0.25),
            _line("Bill Date: 02/11/2026", 98.5, top=0.30),
            _line("Units Consumed: 245 kWh", 99.3, top=0.35),
            _line("Energy Charges: 1220.00", 99.9, top=0.45),
            _line("Fixed Charges: Rs. 150.00", 99.8, top=0.55),
            _line("Total Amount Due: ₹1,830.00", 99.8, top=0.70),
            _line("Due Date: 2026-11-17", 99.7, top=0.80),
        ]
    }
    res = extract_bill_fields(resp)
    fields = res["fields"]

    assert fields["periodStart"] == "2026-10-01"
    assert fields["periodEnd"] == "2026-10-31"
    assert fields["billDate"] == "2026-11-02"
    assert fields["dueDate"] == "2026-11-17"
    assert fields["unitsConsumed"] == Decimal("245.00")
    assert fields["totalAmountDue"] == Decimal("1830.00")
    assert len(fields["lineItems"]) == 2
    assert fields["lineItems"][0] == {"label": "Energy Charges", "amount": Decimal("1220.00")}
    assert fields["lineItems"][1] == {"label": "Fixed Charges", "amount": Decimal("150.00")}
    assert res["flaggedFields"] == []
    assert res["confidenceThreshold"] == 90


def test_extract_pairs_split_column_lines_by_vertical_band():
    resp = {
        "Blocks": [
            _line("Period Start: 01 Sep 2026", 96.0, top=0.08, left=0.05),
            _line("Period End: 30 Sep 2026", 96.0, top=0.12, left=0.05),
            _line("Units Consumed", 95.0, top=0.20, left=0.05),
            _line("220 kWh", 95.0, top=0.205, left=0.70),
            _line("Energy Charges", 98.0, top=0.30, left=0.05),
            _line("1100.00", 98.0, top=0.302, left=0.75),
            _line("Total Payable", 97.0, top=0.40, left=0.05),
            _line("1720.00", 97.0, top=0.401, left=0.75),
        ]
    }
    res = extract_bill_fields(resp)
    fields = res["fields"]

    assert fields["periodStart"] == "2026-09-01"
    assert fields["periodEnd"] == "2026-09-30"
    assert fields["unitsConsumed"] == Decimal("220.00")
    assert fields["totalAmountDue"] == Decimal("1720.00")
    assert fields["lineItems"] == [{"label": "Energy Charges", "amount": Decimal("1100.00")}]
    assert "billDate" in res["flaggedFields"]
    assert "dueDate" in res["flaggedFields"]


def test_extract_drops_low_confidence_below_90_and_flags():
    resp = {
        "Blocks": [
            _line("Period Start: 2026-10-01", 95.0),
            _line("Period End: 2026-10-31", 89.9),  # below 90 -> discarded
            _line("Units Consumed: 245", 85.0),     # below 90 -> discarded
            _line("Total Amount Due: 1830.00", 91.0),
            _line("Energy Charges: 1220.00", 88.0), # below 90 -> discarded
        ]
    }
    res = extract_bill_fields(resp)
    fields = res["fields"]

    assert fields["periodStart"] == "2026-10-01"
    assert fields["periodEnd"] is None
    assert fields["unitsConsumed"] is None
    assert fields["totalAmountDue"] == Decimal("1830.00")
    assert fields["lineItems"] == []
    assert "periodEnd" in res["flaggedFields"]
    assert "unitsConsumed" in res["flaggedFields"]
    assert "lineItems" in res["flaggedFields"]


def test_extract_discards_pii_and_never_returns_unmatched_text():
    resp = {
        "Blocks": [
            _line("Consumer Name: Rahul Sharma", 99.9, top=0.05),
            _line("Address: 42 MG Road, Pune 411001", 99.9, top=0.10),
            _line("Consumer Number: 123456789012", 99.9, top=0.15),
            _line("Meter No: MTR-998877", 99.9, top=0.20),
            _line("Phone: +91 9876543210", 99.9, top=0.25),
            _line("Random unrecognized promotional text 9999", 99.9, top=0.30),
            _line("Total Amount Due: 950.00", 99.5, top=0.40),
        ]
    }
    res = extract_bill_fields(resp)
    serialized = str(res)

    assert "Rahul" not in serialized
    assert "MG Road" not in serialized
    assert "123456789012" not in serialized
    assert "MTR-998877" not in serialized
    assert "9876543210" not in serialized
    assert "promotional" not in serialized
    assert set(res.keys()) == {"fields", "flaggedFields", "confidenceThreshold", "ignored", "largestCharge", "largestChargeMessage"}
    assert res["fields"]["totalAmountDue"] == Decimal("950.00")


def test_extract_matches_arbitrary_label_amount_lines_in_printed_order():
    resp = {
        "Blocks": [
            _line("Bharat Power Distribution Ltd. (Sample)", 99.7),
            _line("Bill Date: 2026-11-02", 99.5),
            _line("Period Start: 2026-10-01", 99.5),
            _line("Period End: 2026-10-31", 99.5),
            _line("Units Consumed: 245 kWh", 99.5),
            _line("Green Power Levy: ₹1,025.50", 99.5),
            _line("Night Rebate Adjustment: 45", 99.5),
            _line("Reliability Charge: Rs. 110.25", 99.5),
            _line("Total Amount Due: 1,180.75", 99.5),
            _line("Due Date: 2026-11-17", 99.5),
        ]
    }
    res = extract_bill_fields(resp)
    assert res["flaggedFields"] == []
    assert res["fields"]["lineItems"] == [
        {"label": "Green Power Levy", "amount": Decimal("1025.50")},
        {"label": "Night Rebate Adjustment", "amount": Decimal("45.00")},
        {"label": "Reliability Charge", "amount": Decimal("110.25")},
    ]


def test_extract_preserves_printed_order_across_split_column_and_single_lines():
    resp = {
        "Blocks": [
            _line("Period Start: 2026-10-01", 99.5, top=0.10, left=0.05),
            _line("Period End: 2026-10-31", 99.5, top=0.15, left=0.05),
            _line("Units Consumed: 245 kWh", 99.5, top=0.20, left=0.05),
            _line("Energy Charges", 99.0, top=0.30, left=0.05),
            _line("1220.00", 99.0, top=0.302, left=0.75),
            _line("Fixed Charges: 150.00", 99.5, top=0.40, left=0.05),
            _line("Total Amount Due: 1370.00", 99.5, top=0.50, left=0.05),
        ]
    }
    res = extract_bill_fields(resp)
    assert res["fields"]["lineItems"] == [
        {"label": "Energy Charges", "amount": Decimal("1220.00")},
        {"label": "Fixed Charges", "amount": Decimal("150.00")},
    ]


def test_extract_excludes_bare_total_and_net_amount_summary_lines():
    resp = {
        "Blocks": [
            _line("Energy Charges: 1220.00", 99.5, top=0.30),
            _line("Total: 1220.00", 99.5, top=0.40),
            _line("Net Amount: 1220.00", 99.5, top=0.45),
            _line("Balance: 0.00", 99.5, top=0.50),
            _line("Amount Due: 1220.00", 99.5, top=0.55),
        ]
    }
    res = extract_bill_fields(resp)
    assert res["fields"]["lineItems"] == [
        {"label": "Energy Charges", "amount": Decimal("1220.00")},
    ]


def test_extract_filters_bare_consumer_meter_and_email_pii():
    resp = {
        "Blocks": [
            _line("Consumer: 1234567890", 99.5, top=0.10),
            _line("Meter: M-998877", 99.5, top=0.15),
            _line("Email: testuser@example.com", 99.5, top=0.20),
            _line("Total Amount Due: 500.00", 99.5, top=0.30),
        ]
    }
    res = extract_bill_fields(resp)
    serialized = str(res)
    assert "1234567890" not in serialized
    assert "M-998877" not in serialized
    assert "testuser@example.com" not in serialized
    assert res["fields"]["lineItems"] == []


def test_extract_matches_digit_prefixed_and_dash_separated_line_items():
    resp = {
        "Blocks": [
            _line("24x7 Supply Charge: 75.00", 99.5, top=0.30),
            _line("Power Factor Rebate - 40.00", 99.5, top=0.40),
        ]
    }
    res = extract_bill_fields(resp)
    assert res["fields"]["lineItems"] == [
        {"label": "24x7 Supply Charge", "amount": Decimal("75.00")},
        {"label": "Power Factor Rebate", "amount": Decimal("40.00")},
    ]


def test_extract_excludes_non_charge_labels_and_notes_ignored():
    resp = {
        "Blocks": [
            _line("Bharat Power Distribution Ltd. (Sample)", 99.5, top=0.02),
            _line("Period Start: 2026-10-01", 99.5, top=0.06),
            _line("Period End: 2026-10-31", 99.5, top=0.09),
            _line("Bill Date: 2026-11-02", 99.5, top=0.12),
            _line("Due Date: 2026-11-17", 99.5, top=0.15),
            _line("Units Consumed: 220 kWh", 99.5, top=0.18),
            _line("HSN CODE: 2716", 99.5, top=0.22),
            _line("Tax Code: 9986", 99.5, top=0.25),
            _line("GST: 120.00", 99.5, top=0.28),
            _line("Contract Demand (KVA): 5 kVA", 99.5, top=0.31),
            _line("Last Month Payment: 1200.00", 99.5, top=0.34),
            _line("Security Deposit Held: Rs. 2,000.00", 99.5, top=0.37),
            _line("Arrears: 300.00", 99.5, top=0.40),
            _line("Sanctioned Load: 5 kW", 99.5, top=0.43),
            _line("Energy Charges: 1100.00", 99.5, top=0.48),
            _line("Fixed Charges: 150.00", 99.5, top=0.52),
            _line("Total Payable: ₹1,250.00", 99.5, top=0.60),
        ]
    }
    res = extract_bill_fields(resp)
    assert res["fields"]["lineItems"] == [
        {"label": "Energy Charges", "amount": Decimal("1100.00")},
        {"label": "Fixed Charges", "amount": Decimal("150.00")},
    ]
    ignored_lower = [x.lower() for x in res["ignored"]]
    assert any("hsn" in x for x in ignored_lower)
    assert any("kva" in x or "demand" in x for x in ignored_lower)
    assert any("last month payment" in x for x in ignored_lower)
    assert any("security deposit" in x for x in ignored_lower)
    assert res["flaggedFields"] == []


def test_extract_rejects_unit_values_as_money_and_second_number_near_total():
    resp = {
        "Blocks": [
            _line("Period Start: 2026-10-01", 99.5, top=0.10),
            _line("Period End: 2026-10-31", 99.5, top=0.14),
            _line("Bill Date: 2026-11-02", 99.5, top=0.18),
            _line("Due Date: 2026-11-17", 99.5, top=0.22),
            _line("Units Consumed: 245 kWh", 99.5, top=0.26),
            _line("Peak Load: 12 kVA", 99.5, top=0.30),
            _line("Solar Export: 50 kWh", 99.5, top=0.34),
            _line("Cycle Length: 31 days", 99.5, top=0.38),
            _line("Load Limit: 8 kW", 99.5, top=0.42),
            _line("Energy Charges: 1500.00", 99.5, top=0.46),
            _line("Total Payable: ₹1,500.00   2,71,98,971", 99.5, top=0.55),
        ]
    }
    res = extract_bill_fields(resp)
    assert res["fields"]["lineItems"] == [
        {"label": "Energy Charges", "amount": Decimal("1500.00")},
    ]
    assert res["fields"]["totalAmountDue"] == Decimal("1500.00")
    assert res["flaggedFields"] == []


def test_extract_total_multiple_matches_uses_first_and_flags_and_strict_dates():
    resp = {
        "Blocks": [
            _line("Tariff Period: 2018-04-01 to 2019-03-31", 99.5, top=0.05),
            _line("Period Start: 1995-01-01", 99.5, top=0.10),
            _line("Period End: 2026-10-31", 99.5, top=0.14),
            _line("Bill Date: 2026-11-02", 99.5, top=0.18),
            _line("Due Date: 2105-01-01", 99.5, top=0.22),
            _line("Units Consumed: 200", 99.5, top=0.26),
            _line("Energy Charges: 1200.00", 99.5, top=0.30),
            _line("Total Amount Due: 1200.00", 99.5, top=0.40),
            _line("Net Payable: 1350.00", 99.5, top=0.50),
        ]
    }
    res = extract_bill_fields(resp)
    assert res["fields"]["periodStart"] is None
    assert res["fields"]["periodEnd"] == "2026-10-31"
    assert res["fields"]["dueDate"] is None
    assert res["fields"]["totalAmountDue"] == Decimal("1200.00")
    assert "periodStart" in res["flaggedFields"]
    assert "dueDate" in res["flaggedFields"]
    assert "totalAmountDue" in res["flaggedFields"]


def test_extract_privacy_drops_pii_including_from_ignored_and_flagged():
    resp = {
        "Blocks": [
            _line("Consumer Number: 998877665544", 99.5, top=0.05),
            _line("Name: Ananya Rao", 99.5, top=0.10),
            _line("Address: 14 Lake View, Mumbai 400076", 99.5, top=0.15),
            _line("Meter Number: MTR-445566", 99.5, top=0.20),
            _line("Mobile: +91 9820012345", 99.5, top=0.25),
            _line("Total Payable: 900.00", 99.5, top=0.40),
        ]
    }
    res = extract_bill_fields(resp)
    serialized = str(res)
    for secret in ("998877665544", "Ananya Rao", "Lake View", "400076", "MTR-445566", "9820012345"):
        assert secret not in serialized
    assert not any("consumer" in x.lower() or "meter" in x.lower() or "mobile" in x.lower() for x in res["ignored"])


def test_extract_accepts_all_label_variants_for_units_dates_and_total():
    resp = {
        "Blocks": [
            _line("Period From: 2026-10-01", 99.5, top=0.05),
            _line("Period To: 2026-10-31", 99.5, top=0.10),
            _line("Issue Date: 2026-11-02", 99.5, top=0.15),
            _line("Pay By: 2026-11-17", 99.5, top=0.20),
            _line("Consumption: 245", 99.5, top=0.25),
            _line("Energy Charges: 1830.00", 99.5, top=0.35),
            _line("Net Payable: ₹1,830.00", 99.5, top=0.45),
        ]
    }
    res = extract_bill_fields(resp)
    assert res["fields"]["periodStart"] == "2026-10-01"
    assert res["fields"]["periodEnd"] == "2026-10-31"
    assert res["fields"]["billDate"] == "2026-11-02"
    assert res["fields"]["dueDate"] == "2026-11-17"
    assert res["fields"]["unitsConsumed"] == Decimal("245.00")
    assert res["fields"]["totalAmountDue"] == Decimal("1830.00")
    assert res["flaggedFields"] == []

    # kWh as explicit units label & Amount Payable
    resp_kwh = {
        "Blocks": [
            _line("Period Start: 2026-09-01", 99.5, top=0.05),
            _line("Period End: 2026-09-30", 99.5, top=0.10),
            _line("Bill Date: 2026-10-02", 99.5, top=0.15),
            _line("Due Date: 2026-10-17", 99.5, top=0.20),
            _line("kWh: 190", 99.5, top=0.25),
            _line("Energy Charges: 1450.00", 99.5, top=0.35),
            _line("Amount Payable: 1450.00", 99.5, top=0.45),
        ]
    }
    res_kwh = extract_bill_fields(resp_kwh)
    assert res_kwh["fields"]["unitsConsumed"] == Decimal("190.00")
    assert res_kwh["fields"]["totalAmountDue"] == Decimal("1450.00")
    assert res_kwh["flaggedFields"] == []


def test_extract_bill_with_no_total_returns_null_and_flags_only_total():
    resp = {
        "Blocks": [
            _line("Period Start: 2026-10-01", 99.5, top=0.05),
            _line("Period End: 2026-10-31", 99.5, top=0.10),
            _line("Bill Date: 2026-11-02", 99.5, top=0.15),
            _line("Due Date: 2026-11-17", 99.5, top=0.20),
            _line("Units: 210", 99.5, top=0.25),
            _line("Energy Charges: 1100.00", 99.5, top=0.35),
        ]
    }
    res = extract_bill_fields(resp)
    assert res["fields"]["totalAmountDue"] is None
    assert res["flaggedFields"] == ["totalAmountDue"]


def test_extract_largest_charge_and_empty_message():
    resp = {
        "Blocks": [
            _line("HSN CODE: 9999", 99.5, top=0.10),
            _line("Security Deposit: Rs. 5000.00", 99.5, top=0.15),
            _line("Fixed Charges: 150.00", 99.5, top=0.20),
            _line("Energy Charges: 1220.00", 99.5, top=0.25),
            _line("Fuel Adjustment: 98.00", 99.5, top=0.30),
            _line("Total Payable: 1468.00", 99.5, top=0.40),
        ]
    }
    res = extract_bill_fields(resp)
    assert res["largestCharge"] == {"label": "Energy Charges", "amount": Decimal("1220.00")}
    assert res["largestChargeMessage"] is None

    empty_res = extract_bill_fields({"Blocks": [_line("Total Payable: 500.00", 99.5, top=0.10)]})
    assert empty_res["largestCharge"] is None
    assert empty_res["largestChargeMessage"] == "charge breakdown not found on this bill."


def test_merge_extracted_pages_split_line_items_and_conflicts():
    p1 = extract_bill_fields({
        "Blocks": [
            _line("Period Start: 2026-10-01", 99.5, top=0.10),
            _line("Period End: 2026-10-31", 99.5, top=0.15),
            _line("Bill Date: 2026-11-02", 99.5, top=0.20),
            _line("Due Date: 2026-11-17", 99.5, top=0.25),
            _line("Units Consumed: 245", 99.5, top=0.30),
            _line("Total Payable: 1830.00", 99.5, top=0.35),
            _line("Energy Charges: 1220.00", 99.5, top=0.40),
        ]
    })
    p2 = extract_bill_fields({
        "Blocks": [
            _line("Energy Charges: 1220.00", 99.5, top=0.10),
            _line("Fixed Charges: 150.00", 99.5, top=0.15),
            _line("Fuel Adjustment: 98.00", 99.5, top=0.20),
        ]
    })
    p3 = extract_bill_fields({
        "Blocks": [
            _line("Electricity Duty: 122.00", 99.5, top=0.10),
            _line("Other Charges: 240.00", 99.5, top=0.15),
        ]
    })
    merged = merge_extracted_pages([p1, p2, p3])
    assert merged["fields"]["periodStart"] == "2026-10-01"
    assert merged["fields"]["totalAmountDue"] == Decimal("1830.00")
    assert merged["fields"]["lineItems"] == [
        {"label": "Energy Charges", "amount": Decimal("1220.00")},
        {"label": "Fixed Charges", "amount": Decimal("150.00")},
        {"label": "Fuel Adjustment", "amount": Decimal("98.00")},
        {"label": "Electricity Duty", "amount": Decimal("122.00")},
        {"label": "Other Charges", "amount": Decimal("240.00")},
    ]
    assert merged["flaggedFields"] == []
    assert merged["largestCharge"] == {"label": "Energy Charges", "amount": Decimal("1220.00")}

    # Conflict case: differing totalAmountDue and differing amount under same label
    c2 = extract_bill_fields({
        "Blocks": [
            _line("Total Payable: 1950.00", 99.5, top=0.10),
            _line("Energy Charges: 1400.00", 99.5, top=0.20),
        ]
    })
    conflicted = merge_extracted_pages([p1, c2])
    assert conflicted["fields"]["totalAmountDue"] == Decimal("1830.00")
    assert conflicted["fields"]["lineItems"] == [{"label": "Energy Charges", "amount": Decimal("1220.00")}]
    assert "totalAmountDue" in conflicted["flaggedFields"]
    assert "lineItems" in conflicted["flaggedFields"]
    assert "conflicts between pages" in [x.lower() for x in conflicted["ignored"]]
