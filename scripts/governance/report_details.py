"""Supporting sections for the authoritative GOV-001 report."""

import re


def extract(source, heading, required=True):
    """Extract a Markdown section up to the next peer or parent heading."""
    pattern = (
        r"(?m)^(#{2,6}) (?:\d+\.\s+)?"
        + heading
        + r"[ \\t]*$"
    )
    match = re.search(pattern, source)

    if not match:
        if required:
            raise ValueError("Missing governance section: " + heading)
        return ""

    level = len(match.group(1))
    rest = source[match.end():]
    boundary = re.search(
        r"(?m)^#{1," + str(level) + r"} ",
        rest
    )
    return rest[:boundary.start()].strip() if boundary else rest.strip()


def subsection(title, content):
    return "### " + title + "\n\n" + content.strip()


def collapse(title, content):
    return [
        "<details>",
        "<summary>" + title + "</summary>",
        "",
        content.strip(),
        "",
        "</details>",
        ""
    ]


def build_details(source):
    delivery = [
        subsection(
            "Daily tasks",
            extract(source, "Daily tasks")
        ),
        subsection(
            "Recently completed activities",
            extract(source, r"Completed — .*")
        ),
        subsection(
            "Technical sequencing sensitivity",
            extract(
                source,
                r"Technical sequencing sensitivity .*"
            )
        )
    ]

    # Preserve detailed effort-buffer figures without repeating
    # the executive effort and budget summaries.
    wbs = extract(source, "Simplified WBS")
    buffer_lines = [
        line for line in wbs.splitlines()
        if line.startswith("**")
    ]

    if not buffer_lines:
        raise ValueError("Missing effort-buffer calculations")

    financial = [
        subsection(
            "Effort-buffer calculations",
            "\n\n".join(buffer_lines)
        )
    ]

    methodology = [
        line.strip()
        for line in source.splitlines()
        if line.startswith((
            "Cost curve uses",
            "Trace mappings are",
            "Resource-constrained float",
            "Critical path and resource-constrained float",
            "Criticality and usable resource float",
            "Warranty: daily checks"
        ))
    ]

    if not methodology:
        raise ValueError("Missing reporting methodology")

    attention = [
        subsection(
            "Assumptions requiring validation",
            extract(source, "Assumptions requiring validation")
        ),
        subsection(
            "Decisions requiring attention",
            extract(source, "Decisions requiring attention")
        ),
        subsection(
            "Governance items due or overdue",
            extract(source, "Overdue items")
            + "\n\n"
            + extract(source, "Upcoming items — next seven days")
        )
    ]

    g2 = extract(source, "G2 readiness")
    g2 = g2.split("### Requirements traceability", 1)[0]

    g2 = "\n".join(
        line for line in g2.splitlines()
        if not line.startswith((
            "![",
            "**Formal G2 authorization:**"
        ))
    ).strip()

    assurance = [
        subsection(
            "Artifact approvals",
            extract(source, "Artifact approvals")
        ),
        subsection("G2 acceptance criteria", g2),
        subsection(
            "Requirements traceability",
            extract(source, "Requirements traceability")
        ),
        subsection(
            "Governance exceptions",
            extract(source, "Governance exceptions")
        )
    ]

    # Consolidate all register references into one index.
    links = sorted(set(re.findall(
        r"\[[^\]]+\]\(registers/[^)]+\.csv\)",
        source
    )))

    # Deduplicate by destination rather than display label.
    by_path = {}
    for link in links:
        path = link.split("](", 1)[1][:-1]
        by_path[path] = link

    references = "\n".join(
        "- " + link for link in by_path.values()
    )

    result = [
        "",
        "## Detailed Program Management",
        "",
        "Expand the relevant section for supporting governance "
        "information. Executive metrics are presented above.",
        ""
    ]

    for title, parts in [
        ("Delivery and schedule detail", delivery),
        ("Financial and effort detail", financial),
        ("RAID and management actions", attention),
        ("Governance and lifecycle assurance", assurance),
        (
            "Reporting methodology and source registers",
            methodology + [
                subsection("Source registers", references)
            ]
        )
    ]:
        result.extend(collapse(title, "\n\n".join(parts)))

    return result
