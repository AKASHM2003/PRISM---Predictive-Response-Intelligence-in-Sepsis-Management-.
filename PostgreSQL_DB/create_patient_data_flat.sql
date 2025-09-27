-- 📁 Create a flattened view for vitals + lab values in past 48 hrs
CREATE OR REPLACE VIEW mimic.patient_data_flat AS
SELECT
    ce.subject_id,
    ce.itemid,
    di.label,
    ce.charttime,
    ce.valuenum,
    ce.valueuom
FROM mimic.chartevents ce
JOIN mimic.d_items di ON ce.itemid = di.itemid
WHERE ce.valuenum IS NOT NULL
  AND ce.charttime::timestamp > NOW() - INTERVAL '48 hours'

UNION ALL

SELECT
    le.subject_id,
    le.itemid,
    dl.label,
    le.charttime,
    le.valuenum,
    le.valueuom
FROM mimic.labevents le
JOIN mimic.d_labitems dl ON le.itemid = dl.itemid
WHERE le.valuenum IS NOT NULL
  AND le.charttime::timestamp > NOW() - INTERVAL '48 hours';
