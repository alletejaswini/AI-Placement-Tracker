# SKILL MATCHING FUNCTION

def calculate_skill_match(student_skills, required_skills):

    student_set = {
        skill.strip().casefold()
        for skill in student_skills
        if skill and skill.strip()
    }

    required_map = {
        skill.strip().casefold(): skill.strip()
        for skill in required_skills
        if skill and skill.strip()
    }

    required_set = set(required_map)

    # MATCHED SKILLS
    matched = student_set.intersection(required_set)

    # MISSING SKILLS
    missing = required_set.difference(student_set)

    # CALCULATE PERCENTAGE
    if len(required_set) == 0:
        percentage = None

    else:
        percentage = round(
            (len(matched) / len(required_set)) * 100,
            2
        )

    # RETURN RESULTS
    return {
        "total_skills": len(required_set),

        "matched_skills": sorted(
            required_map[skill]
            for skill in matched
        ),

        "missing_skills": sorted(
            required_map[skill]
            for skill in missing
        ),

        "match_percentage": percentage
    }


# SAMPLE TEST
if __name__ == "__main__":

    student_skills = [
        "Python",
        "SQL",
        "Machine Learning"
    ]

    required_skills = [
        "Python",
        "SQL",
        "Machine Learning",
        "Deep Learning"
    ]

    result = calculate_skill_match(
        student_skills,
        required_skills
    )

    print("Total Skills:", result["total_skills"])
    print("Matched Skills:", result["matched_skills"])
    print("Missing Skills:", result["missing_skills"])
    print("Match Percentage:", result["match_percentage"])