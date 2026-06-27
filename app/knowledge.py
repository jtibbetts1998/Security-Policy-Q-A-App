"""Curated, compact public knowledge used by the GRC Q&A mode.

The content is intentionally summarized rather than copied from source material.
Users should verify time-sensitive or contract-specific conclusions against the
linked official source.
"""

KNOWLEDGE_ENTRIES = [
    {
        "reference": "GRC-01",
        "title": "Governance, risk, and compliance",
        "source_name": "NIST Cybersecurity Framework 2.0",
        "source_url": "https://www.nist.gov/cyberframework",
        "content": (
            "Governance establishes direction, accountability, policy, and oversight. "
            "Risk management identifies, analyzes, prioritizes, treats, and monitors uncertainty that could affect objectives. "
            "Compliance evaluates whether obligations such as laws, regulations, contracts, standards, and internal policies are being met. "
            "A mature GRC program connects these activities rather than managing them as isolated checklists."
        ),
    },
    {
        "reference": "GRC-02",
        "title": "Policy hierarchy",
        "source_name": "GRC practice overview",
        "source_url": "https://www.nist.gov/cyberframework",
        "content": (
            "A policy states management intent and mandatory direction. A standard defines specific mandatory requirements that support policy. "
            "A procedure gives step-by-step instructions for performing an activity. Guidelines are recommended practices and are normally more flexible. "
            "Organizations should define these terms consistently, assign owners, approve changes, track versions, and review documents on a planned cadence."
        ),
    },
    {
        "reference": "GRC-03",
        "title": "Risk assessment lifecycle",
        "source_name": "NIST SP 800-30 Rev. 1",
        "source_url": "https://csrc.nist.gov/pubs/sp/800/30/r1/final",
        "content": (
            "Risk assessment generally includes preparing for the assessment, identifying threat sources and events, identifying vulnerabilities and predisposing conditions, "
            "estimating likelihood and impact, determining risk, communicating results, and maintaining the assessment as conditions change. "
            "Risk decisions should record assumptions, scope, methodology, owners, treatment choices, and accepted residual risk."
        ),
    },
    {
        "reference": "GRC-04",
        "title": "Security controls and evidence",
        "source_name": "NIST SP 800-53 Rev. 5",
        "source_url": "https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final",
        "content": (
            "A control is a safeguard or countermeasure used to manage risk. Controls may be administrative, technical, or physical and may be preventive, detective, or corrective. "
            "Evidence should demonstrate both design and operation. Examples include approved policies, configurations, screenshots, tickets, logs, training records, access reviews, "
            "test results, meeting records, and interviews. Evidence should be relevant, current, attributable, and protected from unauthorized change."
        ),
    },
    {
        "reference": "GRC-05",
        "title": "Plans of action and milestones",
        "source_name": "NIST SP 800-53 Rev. 5, CA-5",
        "source_url": "https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final",
        "content": (
            "A plan of action and milestones, often called a POA&M, documents a known weakness and the actions required to remediate it. "
            "Useful fields include the affected requirement, weakness description, risk or severity, responsible owner, planned milestones, resources, target date, status, and closure evidence. "
            "A POA&M is a management tool and does not automatically make a noncompliant requirement acceptable; framework-specific rules determine whether and how it may be used."
        ),
    },
    {
        "reference": "CMMC-01",
        "title": "CMMC purpose and applicability",
        "source_name": "32 CFR Part 170, sections 170.1 and 170.3",
        "source_url": "https://www.ecfr.gov/current/title-32/part-170",
        "content": (
            "The Department of Defense CMMC Program establishes requirements for defense contractors and subcontractors to implement prescribed cybersecurity standards for safeguarding "
            "Federal Contract Information and Controlled Unclassified Information. It also establishes assessment requirements for relevant contractor information systems. "
            "Contract and solicitation language determines the required CMMC status for a specific procurement."
        ),
    },
    {
        "reference": "CMMC-02",
        "title": "CMMC model levels",
        "source_name": "32 CFR Part 170, section 170.14",
        "source_url": "https://www.ecfr.gov/current/title-32/part-170#p-170.14",
        "content": (
            "CMMC has three levels. Level 1 uses the basic safeguarding requirements in FAR 52.204-21. Level 2 uses the security requirements in NIST SP 800-171 Revision 2. "
            "Level 3 adds selected enhanced security requirements from NIST SP 800-172 and requires a qualifying Level 2 status first. "
            "The required level and assessment type are established by the applicable contract requirement."
        ),
    },
    {
        "reference": "CMMC-03",
        "title": "Level 1 assessment",
        "source_name": "32 CFR Part 170, section 170.15",
        "source_url": "https://www.ecfr.gov/current/title-32/part-170#p-170.15",
        "content": (
            "CMMC Level 1 uses an annual self-assessment and an affirmation of compliance. All Level 1 security requirements must be met for Final Level 1 status, "
            "and POA&Ms are not permitted for Level 1. Results are submitted in the Supplier Performance Risk System or its successor capability."
        ),
    },
    {
        "reference": "CMMC-04",
        "title": "Level 2 assessment paths",
        "source_name": "32 CFR Part 170, sections 170.16 and 170.17",
        "source_url": "https://www.ecfr.gov/current/title-32/part-170",
        "content": (
            "CMMC Level 2 may require either a self-assessment or a certification assessment by an authorized C3PAO, depending on the solicitation or contract. "
            "Level 2 is based on NIST SP 800-171 Revision 2. Affirmation requirements apply, and POA&M use is allowed only within the conditions and closeout timeframes established by the CMMC rule."
        ),
    },
    {
        "reference": "CMMC-05",
        "title": "Level 3 assessment",
        "source_name": "32 CFR Part 170, section 170.18",
        "source_url": "https://www.ecfr.gov/current/title-32/part-170#p-170.18",
        "content": (
            "CMMC Level 3 requires a Final Level 2 C3PAO status for the relevant assessment scope before the Level 3 assessment. "
            "DCMA DIBCAC conducts the Level 3 certification assessment using the applicable Level 2 and selected NIST SP 800-172 requirements. "
            "Affirmation is required at assessment and annually thereafter."
        ),
    },
    {
        "reference": "CMMC-06",
        "title": "CMMC scoping",
        "source_name": "32 CFR Part 170, section 170.19",
        "source_url": "https://www.ecfr.gov/current/title-32/part-170#p-170.19",
        "content": (
            "CMMC scoping identifies the people, technology, facilities, and external service providers relevant to the assessment. "
            "Organizations should document information flows, asset categories, network boundaries, security protection assets, specialized assets, and connections to systems outside the scope. "
            "Poor scoping can increase assessment risk or leave required assets unassessed."
        ),
    },
    {
        "reference": "CMMC-07",
        "title": "CMMC POA&M rules",
        "source_name": "32 CFR Part 170, section 170.21",
        "source_url": "https://www.ecfr.gov/current/title-32/part-170#p-170.21",
        "content": (
            "CMMC POA&M use is framework-specific. Level 1 does not permit POA&Ms. Conditional Level 2 and Level 3 statuses may use POA&Ms only when the rule's eligibility, scoring, "
            "prohibited-requirement, and closeout conditions are satisfied. Required closeout activities generally must be completed within the rule's stated timeframe."
        ),
    },
    {
        "reference": "CMMC-08",
        "title": "CMMC version awareness",
        "source_name": "32 CFR Part 170 and NIST SP 800-171",
        "source_url": "https://www.ecfr.gov/current/title-32/part-170",
        "content": (
            "The current CMMC rule in 32 CFR Part 170 incorporates NIST SP 800-171 Revision 2 for Level 2, even though NIST has separately published Revision 3. "
            "A compliance system should label the framework version attached to every requirement, assessment, and piece of evidence so content from different revisions is not silently mixed."
        ),
    },
    {
        "reference": "GRC-06",
        "title": "Control assessment",
        "source_name": "NIST SP 800-171A Rev. 2",
        "source_url": "https://csrc.nist.gov/pubs/sp/800/171/a/r2/final",
        "content": (
            "Control assessment determines whether requirements are implemented as intended, operating as intended, and producing the desired outcome. "
            "Common assessment methods include examine, interview, and test. A defensible conclusion links each determination to specific, sufficient, and current evidence."
        ),
    },
    {
        "reference": "GRC-07",
        "title": "Audit readiness",
        "source_name": "GRC practice overview",
        "source_url": "https://www.nist.gov/cyberframework",
        "content": (
            "Audit readiness is improved by defining scope early, assigning control owners, maintaining an evidence inventory, validating evidence before the assessment, resolving contradictions, "
            "tracking open gaps, and rehearsing interviews. Documentation should reflect actual operations; polished documents that conflict with practice create assessment risk."
        ),
    },
]
