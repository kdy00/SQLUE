-- Case 002 sample data: 27 fictional students.
-- Booth sizes: goods = 7 (closed, more than 5), lottery = 5 (boundary), height_prize = 4.
-- Roles are shuffled across student ids on purpose, so the answer is not easy to guess from the id.

INSERT INTO students (student_id, name, height) VALUES
  (101, 'Gwak Won-dong', 182),  -- height_prize (max height 182)
  (102, 'Kim Seo-min', 171),  -- goods
  (103, 'Kim Yeon-gyu', 177),  -- goods
  (104, 'Kim Yeon-dong', 182),  -- red herring: violates (1), boundary
  (105, 'Kim Uk-hyeon', 177),
  (106, 'Kim Un-hae', 190),  -- red herring: skipped the lottery
  (107, 'Im Seo-hyeon', 187),
  (108, 'Son Min-jae', 195),
  (109, 'Shin Gyu-min', 159),
  (110, 'Shin Jun-dong', 195),  -- red herring: violates (4), 3rd prize
  (111, 'Oh Bin-gyeong', 170),  -- goods and height_prize
  (112, 'Yu Ju-myeong', 162),  -- red herring: violates (1)
  (113, 'Yu Hwa-byeong', 190),  -- goods
  (114, 'Yun Kim', 189),
  (115, 'Lee U-min', 173),
  (116, 'Lee Hyeon-seok', 169),  -- height_prize
  (117, 'Park Yeon-gyeong', 190),  -- wallet owner
  (118, 'Im Hui-jae', 164),  -- height_prize
  (119, 'Jang Beom-jun', 191),
  (120, 'Jang Seok-min', 174),
  (121, 'Jang Ho-jae', 156),  -- goods
  (122, 'Jeon Jin-ha', 178),
  (123, 'Jeong U-yeon', 178),
  (124, 'Jeong Ji-yeon', 184),
  (125, 'Cha Tae-jun', 182),
  (126, 'Choi Ho-seung', 160),  -- goods
  (127, 'Ho Ji', 190);  -- red herring: violates (3), also in goods

INSERT INTO booth_participants (student_id, booth) VALUES
  -- lottery: exactly 5
  (104, 'lottery'),
  (110, 'lottery'),
  (112, 'lottery'),
  (117, 'lottery'),
  (127, 'lottery'),
  -- goods: 7 (more than 5)
  (102, 'goods'),
  (103, 'goods'),
  (111, 'goods'),
  (113, 'goods'),
  (121, 'goods'),
  (126, 'goods'),
  (127, 'goods'),
  -- height_prize: 4 (all 182 cm or shorter)
  (101, 'height_prize'),
  (111, 'height_prize'),
  (116, 'height_prize'),
  (118, 'height_prize');

INSERT INTO lottery_results (student_id, prize_rank) VALUES
  (104, 5),
  (110, 3),
  (112, 5),
  (117, 5),
  (127, 5);
