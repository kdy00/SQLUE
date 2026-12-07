-- Case 002 answer: the wallet owner.
SELECT s.name
FROM students s
JOIN lottery_results l ON l.student_id = s.student_id
WHERE l.prize_rank = 5
  AND s.height > 182
  AND NOT EXISTS (
    SELECT 1 FROM booth_participants b
    WHERE b.student_id = s.student_id
      AND (b.booth = 'height_prize'
           OR b.booth IN (SELECT booth FROM booth_participants
                          GROUP BY booth HAVING COUNT(*) > 5))
  );
