-- One row per interventional study with actual start date.
-- Status filtering and event coding are done in build_dataset.py, because the
-- exact casing of overall_status differs between AACT versions.
-- Columns marked (VERIFY) come from memory of the AACT schema, not from the docs
-- I could read. If the query errors, check them on the Schema page.

SELECT
    s.nct_id,
    s.overall_status,
    s.study_type,
    s.phase,
    s.start_date,
    s.start_date_type,
    s.completion_date,
    s.completion_date_type,
    s.verification_date,
    s.study_first_submitted_date,
    s.number_of_arms,
    s.enrollment,
    s.enrollment_type,
    sp.agency_class                      AS lead_sponsor_class,   -- (VERIFY) sponsors.agency_class
    d.allocation,                                                  -- (VERIFY) designs.*
    d.intervention_model,
    d.masking,
    d.primary_purpose,
    cv.number_of_facilities,
    cv.has_us_facility,
    cv.registered_in_calendar_year,
    cv.nlm_download_date,
    (SELECT COUNT(DISTINCT c.name)
       FROM ctgov.countries c
      WHERE c.nct_id = s.nct_id)         AS n_countries,
    (SELECT STRING_AGG(DISTINCT bc.mesh_term, '|')
       FROM ctgov.browse_conditions bc
      WHERE bc.nct_id = s.nct_id)        AS mesh_conditions
FROM ctgov.studies s
LEFT JOIN ctgov.sponsors sp
       ON sp.nct_id = s.nct_id
      AND LOWER(sp.lead_or_collaborator) = 'lead'                  -- (VERIFY)
LEFT JOIN ctgov.designs d
       ON d.nct_id = s.nct_id
LEFT JOIN ctgov.calculated_values cv
       ON cv.nct_id = s.nct_id
WHERE UPPER(s.study_type) = 'INTERVENTIONAL'
  AND s.start_date IS NOT NULL
  AND UPPER(s.start_date_type) = 'ACTUAL'
  AND s.start_date >= DATE '2008-01-01';
