-- The preferences view contains side, prompt, chosen, and rejected only.
-- Whitespace matches Python str.split(), including non-ASCII whitespace.
CREATE OR REPLACE TEMP TABLE pair_keys AS
WITH normalized AS (
    SELECT side,
        trim(regexp_replace(nfc_normalize(prompt), '[\x{0009}-\x{000D}\x{001C}-\x{0020}\x{0085}\x{00A0}\x{1680}\x{2000}-\x{200A}\x{2028}\x{2029}\x{202F}\x{205F}\x{3000}]+', ' ', 'g')) AS prompt,
        trim(regexp_replace(nfc_normalize(chosen), '[\x{0009}-\x{000D}\x{001C}-\x{0020}\x{0085}\x{00A0}\x{1680}\x{2000}-\x{200A}\x{2028}\x{2029}\x{202F}\x{205F}\x{3000}]+', ' ', 'g')) AS chosen,
        trim(regexp_replace(nfc_normalize(rejected), '[\x{0009}-\x{000D}\x{001C}-\x{0020}\x{0085}\x{00A0}\x{1680}\x{2000}-\x{200A}\x{2028}\x{2029}\x{202F}\x{205F}\x{3000}]+', ' ', 'g')) AS rejected
    FROM preferences
), hashes AS (
    SELECT side, sha256(prompt) AS prompt_hash,
        sha256(chosen) AS chosen_hash, sha256(rejected) AS rejected_hash
    FROM normalized
)
SELECT side, prompt_hash,
    sha256(prompt_hash || ':' || least(chosen_hash, rejected_hash)
        || ':' || greatest(chosen_hash, rejected_hash)) AS key,
    CASE WHEN chosen_hash < rejected_hash THEN 0
         WHEN chosen_hash > rejected_hash THEN 1 END AS orientation
FROM hashes;

WITH prompts AS (
    SELECT prompt_hash,
        count(*) FILTER (WHERE side = 'old') AS old_prompt_count,
        count(*) FILTER (WHERE side = 'new') AS new_prompt_count
    FROM pair_keys GROUP BY prompt_hash
), pairs AS (
    SELECT key, prompt_hash,
        count(*) FILTER (WHERE side = 'old') AS old_count,
        count(*) FILTER (WHERE side = 'new') AS new_count,
        min(orientation) FILTER (WHERE side = 'old') AS old_orientation,
        min(orientation) FILTER (WHERE side = 'new') AS new_orientation,
        bool_or(orientation IS NULL) AS identical_answers
    FROM pair_keys GROUP BY key, prompt_hash
)
SELECT key,
    CASE WHEN old_prompt_count > 1 OR new_prompt_count > 1
                   OR old_count > 1 OR new_count > 1 OR identical_answers
         THEN 'ambiguous'
         WHEN old_count = 0 THEN 'only_in_new'
         WHEN new_count = 0 THEN 'only_in_old'
         WHEN old_orientation <> new_orientation THEN 'reversed'
         ELSE 'same_orientation' END AS classification,
    old_count, new_count
FROM pairs JOIN prompts USING (prompt_hash)
ORDER BY key;
