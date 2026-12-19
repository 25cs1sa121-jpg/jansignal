"""Builds the action brief for a hotspot.

The AI groups similar complaints. This file turns those groups into a short brief,
using a checklist for each department. No outside AI service is called.
"""

CHECKLISTS = {
    "Banking & Financial Services": [
        "Ask the branch manager for the status of each reported case.",
        "Freeze and investigate any account with a reported fraud.",
        "Give each customer a written reply with a date."],
    "Corruption & Bribery": [
        "Pass the complaints to the vigilance officer, not the office being reported.",
        "Protect the identity of the people who complained.",
        "Check recent files at that office for unexplained delays."],
    "Education & Schools": [
        "Send the block education officer to inspect the school.",
        "Close off unsafe rooms until they are repaired.",
        "Arrange cover for absent teachers and clear pending payments."],
    "Electricity": [
        "Send a line crew to make loose wires and fallen poles safe.",
        "Check the local transformer and fix the cause of repeated faults.",
        "Tell residents when power will be back."],
    "Employment & Labour": [
        "Send a labour inspector to the sites that were named.",
        "Stop work wherever safety equipment is missing.",
        "Recover unpaid wages and clear pending cards."],
    "Healthcare & Hospitals": [
        "Ask the chief medical officer to review emergency cover and ambulance times.",
        "Deep-clean the areas where patients reported infection risks.",
        "Restock medicines and confirm that scheme cards are accepted."],
    "Land Records & Revenue": [
        "List the pending cases with the tehsildar and set a date for each.",
        "Correct record errors and confirm them in writing.",
        "Send a surveyor to disputed boundaries."],
    "Municipal Certificates": [
        "Clear applications that have passed their time limit first.",
        "Put applicants with job or admission deadlines at the front.",
        "Publish one list of required documents."],
    "Pension & Provident Fund": [
        "Restart stopped pensions while the paperwork is checked.",
        "Fix wrong bank details and confirm them with the pensioner.",
        "Give every pending claim a named officer and a date."],
    "Police & Law and Order": [
        "Increase patrols at the reported spots, especially after dark.",
        "Assign an officer to each open theft or harassment case.",
        "Update the people who complained on what was done."],
    "Ration & Public Distribution System": [
        "Inspect the ration shop's stock, scales and opening hours.",
        "Replace spoiled grain straight away.",
        "Restore cards that were cancelled by mistake."],
    "Roads & Infrastructure": [
        "Put barriers and warning signs at dangerous spots today.",
        "Send an engineer to inspect damaged bridges, railings and drain covers.",
        "Schedule permanent repairs and publish the date."],
    "Sanitation & Garbage": [
        "Clear the waste and blocked drains that were reported.",
        "Spray against mosquitoes where people mention illness.",
        "Restart regular collection and check it for two weeks."],
    "Water Supply": [
        "Test the water and stop supply if it is contaminated.",
        "Send tankers to areas that have no water.",
        "Repair the line, pump or valve and confirm with residents."],
}
DEADLINES = {"Critical": "Act within 24 hours", "High": "Act within 3 days", "Normal": "Act within 2 weeks"}


def build_brief(category, place, level, issues):
    """issues is a list of complaint groups, most serious first."""
    total = sum(len(group) for group in issues)
    unsafe = sum(int(group["is_safety"].sum()) for group in issues)
    summary = f"{total} complaint{'s' if total != 1 else ''} about {category.lower()} in {place}."
    if unsafe:
        summary += f" {unsafe} mention{'s' if unsafe == 1 else ''} a safety risk, so check those first."
    else:
        summary += " None mention a safety risk."
    return {
        "title": f"{category}, {place}",
        "deadline": DEADLINES[level],
        "summary": summary,
        "steps": CHECKLISTS.get(category, ["Contact the people who complained and inspect the site."]),
        "evidence": [group["text"].iloc[0] for group in issues[:3]],
    }


def as_text(brief):
    lines = ["JANSIGNAL ACTION BRIEF", brief["title"], brief["deadline"], "", brief["summary"], "", "What to do"]
    lines += [f"{n}. {step}" for n, step in enumerate(brief["steps"], 1)]
    lines += ["", "What people are saying"] + [f"- {text}" for text in brief["evidence"]]
    lines += ["", "Built automatically from complaint data. Please check it before acting."]
    return "\r\n".join(lines)
