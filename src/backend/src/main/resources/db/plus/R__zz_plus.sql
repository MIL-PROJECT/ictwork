-- 신규 AI+ 시연 DB 전용. R__zy_plus의 가상 인원과 기존 시연 계정·부서 관계를 확인한다.
-- 이 범위의 행이 이미 있으면 전체를 건너뛴다. 달력·문서·읽음 상태 등 시연 후의 편집을 보존한다.
SET @p_now = UTC_TIMESTAMP() + INTERVAL 9 HOUR;
SET @p_day = DATE(@p_now);
SET @p_ok = EXISTS (
    SELECT 1 FROM account a
    JOIN personnel p ON p.id = a.personnel_id AND p.active
    JOIN department d ON d.id = p.department_id AND d.active
    JOIN role_assignment r ON r.account_id = a.id AND r.active AND r.department_id = d.parent_id
    WHERE a.id = 108 AND a.active AND a.login_id = 'bn1-co1-admin' AND p.id = 5
      AND d.id = 5 AND d.parent_id = 2 AND r.role_code = 'DEPT_ADMIN'
) AND EXISTS (SELECT 1 FROM personnel WHERE id = 83002 AND department_id = 2 AND memo = '[가상] 접수 지원 담당')
  AND EXISTS (SELECT 1 FROM personnel WHERE id = 83000 AND department_id = 5 AND memo = '[가상] 문서 편집 담당')
  AND NOT EXISTS (SELECT 1 FROM calendar_event WHERE id BETWEEN 1750001 AND 1750012)
  AND NOT EXISTS (SELECT 1 FROM directive WHERE id BETWEEN 1750001 AND 1750004)
  AND NOT EXISTS (SELECT 1 FROM directive_audit WHERE id BETWEEN 1750001 AND 1750004)
  AND NOT EXISTS (SELECT 1 FROM notification WHERE id BETWEEN 1750001 AND 1750004)
  AND NOT EXISTS (SELECT 1 FROM doc_node WHERE id BETWEEN 1750000 AND 1750006
                  OR (department_id = 5 AND parent_id IS NULL AND name = '사내 IT 업무 자료'))
  AND NOT EXISTS (SELECT 1 FROM stored_file WHERE id BETWEEN 1750001 AND 1750006)
  AND NOT EXISTS (SELECT 1 FROM equipment WHERE id BETWEEN 1750001 AND 1750008 OR serial_number LIKE 'PLUS-OFFICE-%')
  AND NOT EXISTS (SELECT 1 FROM location WHERE id BETWEEN 1750001 AND 1750003 OR name LIKE '사내 IT센터 %')
  AND NOT EXISTS (SELECT 1 FROM approval_route WHERE id BETWEEN 1750001 AND 1750006)
  AND NOT EXISTS (SELECT 1 FROM attribute_def WHERE id BETWEEN 1750001 AND 1750004)
  AND NOT EXISTS (SELECT 1 FROM attribute_revision WHERE id BETWEEN 1750001 AND 1750004);

-- 달력은 날짜만 저장하므로 개인 일정 제목에 시간대를 명시한다. 첫 두 회의가 30분 겹친다.
INSERT INTO calendar_event (id, account_id, title, start_date, end_date, color, important, weekdays_only, created_at, updated_at)
SELECT 1750000 + v.n, 108, v.title, DATE_ADD(@p_day, INTERVAL v.first_day DAY), DATE_ADD(@p_day, INTERVAL v.last_day DAY),
       v.color, v.important, FALSE, @p_now - INTERVAL 6 DAY, @p_now - INTERVAL 6 DAY
FROM (VALUES
    ROW(1, '10:00~11:00 문서함 분류 회의', 0, 0, 'Primary', TRUE),
    ROW(2, '10:30~11:30 프린터 이용 현황 회의', 0, 0, 'Warning', TRUE),
    ROW(3, '14:00~14:40 신규 입사자 교육 자료 검토', 0, 0, 'Success', FALSE),
    ROW(4, '16:00~16:20 할 일 · 회의록과 담당자 목록 공유', 0, 0, 'Danger', TRUE),
    ROW(5, '09:00~09:20 할 일 · 회의실 예약 현황 확인', 1, 1, 'Primary', FALSE),
    ROW(6, '13:00~14:00 사내 IT 문서함 사용 교육', 1, 1, 'Success', TRUE),
    ROW(7, '15:00~15:30 노트북 대여 일정 조율', 2, 2, 'Warning', FALSE),
    ROW(8, '할 일 · 스캐너 이용 안내문 의견 취합', 3, 5, 'Primary', FALSE),
    ROW(9, '11:00~11:40 사내 IT 지원 주간 회의', 7, 7, 'Primary', TRUE),
    ROW(10, '16:00~16:30 할 일 · 대여 현황표 마감', 9, 9, 'Warning', TRUE),
    ROW(11, '14:00~14:30 사무용 모니터 수요 조사', -2, -2, 'Success', FALSE),
    ROW(12, '09:30~10:00 할 일 · 프린터 이용 통계 정리', -1, -1, 'Primary', FALSE)
) v(n, title, first_day, last_day, color, important)
WHERE @p_ok;

-- 명의 부서장의 지시사항과 생성 기록. 알림은 해당 부서 소속인 시연 계정의 수신 설정을 따른다.
INSERT INTO directive (id, department_id, named_account_id, written_by_account_id, content, directive_date, created_at)
SELECT 1750000 + v.n, v.dept, a.id, a.id, v.body, DATE(DATE_SUB(@p_now, INTERVAL v.age_minutes MINUTE)),
       DATE_SUB(@p_now, INTERVAL v.age_minutes MINUTE)
FROM (VALUES
    ROW(1, 2, 103, 'CO_CMDR', 2880, '[공지] 사내 IT 지원 창구에서 노트북 대여 신청을 받습니다. 사용 기간과 반납 예정일을 신청서에 함께 적어 주세요.'),
    ROW(2, 5, 105, 'SEC_LEAD', 1440, '[업무 안내] 새로 등록하는 안내문은 문서함 분류 기준에 맞춰 보관해 주세요. 중복 자료는 원본 위치와 최신 개정일을 기록해 주세요.'),
    ROW(3, 2, 103, 'CO_CMDR', 20, '[공지] 신규 입사자 문서함 교육은 내일 13시부터 한 시간 동안 진행합니다. 신청 인원과 교육용 노트북 수량을 확인해 주세요.'),
    ROW(4, 5, 105, 'SEC_LEAD', 0, '[자료 요청] 프린터 이용 현황 회의에서 지난주 출력 건수와 혼잡 시간대를 확인해 주세요. 회의록에 담당자와 후속 일정을 적어 오늘 16시 20분까지 공유해 주세요.')
) v(n, dept, author_id, role_code, age_minutes, body)
JOIN account a ON a.id = v.author_id AND a.active
JOIN role_assignment r ON r.account_id = a.id AND r.department_id = v.dept AND r.role_code = v.role_code AND r.active
WHERE @p_ok;

INSERT INTO directive_audit (id, directive_id, action, account_id, acted_at)
SELECT id, id, 'CREATE', written_by_account_id, created_at
FROM directive WHERE @p_ok AND id BETWEEN 1750001 AND 1750004;

INSERT INTO notification (id, account_id, type, message, link, read_at, created_at)
SELECT d.id, 108, 'DIRECTIVE', CONCAT('[', dep.name, '] ', d.content), CONCAT('/directives?id=', d.id),
       IF(d.id <= 1750002, d.created_at + INTERVAL 15 MINUTE, NULL), d.created_at
FROM directive d JOIN department dep ON dep.id = d.department_id AND dep.active
WHERE @p_ok AND d.id BETWEEN 1750001 AND 1750004
  AND NOT EXISTS (SELECT 1 FROM notification_setting WHERE account_id = 108 AND type = 'DIRECTIVE' AND NOT enabled);

-- 소속 부서 문서함. 미리보기와 다운로드가 같은 UTF-8 본문을 읽도록 크기·해시도 본문에서 계산한다.
INSERT INTO doc_box (department_id, created_at)
SELECT 5, @p_now - INTERVAL 7 DAY FROM DUAL WHERE @p_ok AND NOT EXISTS (SELECT 1 FROM doc_box WHERE department_id = 5);

INSERT INTO doc_node (id, department_id, parent_id, kind, name, created_by_account_id, created_at, updated_by_account_id, updated_at)
SELECT 1750000, 5, NULL, 'FOLDER', '사내 IT 업무 자료', 108, @p_now - INTERVAL 7 DAY, 108, @p_now FROM DUAL WHERE @p_ok;

SET @p_docs = JSON_ARRAY(
    JSON_ARRAY('문서함 분류 기준', '안내문은 이용 방법, 신청서는 서식, 회의록은 회의 기록으로 분류합니다.',
        '파일명은 업무명과 문서 종류를 조합합니다. 개정할 때에는 변경일과 담당자를 첫 줄에 남겨 주세요.',
        '이번 회의에서는 중복 문서의 보관 위치와 최신본을 구별하는 방법을 결정합니다.'),
    JSON_ARRAY('프린터 이용 현황', '지난주 접수한 출력 작업은 총 84건입니다. 공용 사무실 52건, 자료실 32건으로 집계했습니다.',
        '10시부터 11시 사이에 29건이 몰렸습니다. 대기 시간은 기록하지 않아 이용자가 얼마나 기다렸는지는 알 수 없습니다.',
        '회의 안건은 안내문 게시 위치와 다음 주 대기 시간 조사 방법입니다.'),
    JSON_ARRAY('회의실 예약 안내', '예약할 때에는 회의 목적, 예상 인원, 시작 시각과 종료 시각을 입력합니다.',
        '일정이 겹치면 기존 예약자와 대체 시간대를 협의합니다. 변경이 확정되면 참석자에게 새 일정을 공유합니다.',
        '회의를 취소할 때에는 다른 팀이 이용할 수 있도록 예약을 해제합니다.'),
    JSON_ARRAY('노트북 대여 신청서', '신청 부서 __________   담당자 __________   요청 수량 ____ 대',
        '사용 목적 ____________________   사용 시작일 __________   반납 예정일 __________',
        '대여 장소 __________   함께 필요한 물품 __________   반납 확인자 __________'),
    JSON_ARRAY('신규 입사자 교육 일정', CONCAT(DATE_FORMAT(@p_day + INTERVAL 1 DAY, '%Y-%m-%d'), ' 13시부터 14시까지 사내 IT센터 교육실에서 진행합니다.'),
        '13시에는 공유 문서 검색을 실습하고 13시 25분부터는 회의실 예약 신청서를 작성합니다.',
        '13시 50분에 질문을 받습니다. 교육 담당자는 참석 인원과 실습용 노트북 수량을 미리 확인합니다.'),
    JSON_ARRAY('주간 회의록', '지난 회의에서 문서함에 신청서 원본을 한 부씩 두고 복사본으로 작성하기로 했습니다.',
        '문서 편집 담당은 새 분류 기준안을 작성했고, 회의실 예약 담당은 안내문에 일정 변경 절차를 추가했습니다.',
        '다음 회의에서 프린터 이용 통계와 신규 입사자 교육 준비 현황을 검토합니다.')
);

SET @p_texts = (
    SELECT JSON_ARRAYAGG(JSON_OBJECT('n', n, 'title', title, 'body',
        CONCAT_WS(CHAR(10 USING utf8mb4), CONCAT('[가상] 사내 IT ', title), '', line1, line2, line3)))
    FROM JSON_TABLE(@p_docs, '$[*]' COLUMNS(n FOR ORDINALITY, title VARCHAR(80) PATH '$[0]',
        line1 VARCHAR(500) PATH '$[1]', line2 VARCHAR(500) PATH '$[2]', line3 VARCHAR(500) PATH '$[3]')) src
);

INSERT INTO stored_file (id, purpose, linked, uploaded_by_account_id, original_name, extension, size, sha256, created_at, linked_at)
SELECT 1750000 + d.n, 'DOC_BOX', TRUE, 108, CONCAT('사내 IT ', d.title, '.txt'), 'txt',
       OCTET_LENGTH(d.body), SHA2(d.body, 256), @p_now - INTERVAL 1 DAY, @p_now - INTERVAL 1 DAY
FROM JSON_TABLE(@p_texts, '$[*]' COLUMNS(n INT PATH '$.n', title VARCHAR(80) PATH '$.title',
    body VARCHAR(2000) CHARACTER SET utf8mb4 PATH '$.body')) d WHERE @p_ok;

INSERT INTO stored_file_body (file_id, data)
SELECT 1750000 + d.n, d.body
FROM JSON_TABLE(@p_texts, '$[*]' COLUMNS(n INT PATH '$.n', body VARCHAR(2000) CHARACTER SET utf8mb4 PATH '$.body')) d WHERE @p_ok;

INSERT INTO doc_node (id, department_id, parent_id, kind, name, file_id, size, created_by_account_id, created_at, updated_by_account_id, updated_at)
SELECT f.id, 5, 1750000, 'FILE', f.original_name, f.id, f.size, 108, f.created_at, 108, f.linked_at
FROM stored_file f WHERE @p_ok AND f.id BETWEEN 1750001 AND 1750006;

-- 관리 화면의 기본 결재 경로. 상속받던 검토·결재 순서는 유지한다.
INSERT INTO approval_route (id, department_id, doc_type)
SELECT 1750000 + v.n, v.dept, v.doc_type
FROM (VALUES ROW(1, 2, 'SEND'), ROW(2, 2, 'RECEIVE'), ROW(3, 2, 'COMPLETE'),
             ROW(4, 5, 'SEND'), ROW(5, 5, 'RECEIVE'), ROW(6, 5, 'COMPLETE')) v(n, dept, doc_type)
WHERE @p_ok AND NOT EXISTS (SELECT 1 FROM approval_route x WHERE x.department_id = v.dept AND x.doc_type = v.doc_type);

INSERT INTO approval_route_step (route_id, step_order, kind, position)
SELECT r.id, s.step_order, s.kind, s.position
FROM approval_route r
JOIN approval_route parent_route ON parent_route.department_id = 1 AND parent_route.doc_type = r.doc_type
JOIN approval_route_step s ON s.route_id = parent_route.id
WHERE @p_ok AND r.id BETWEEN 1750001 AND 1750006;

-- 관리 대상 부서와 소속 부서의 추가 특성. 초기 정의 외에 수정 이력이 있는 묶음은 그대로 둔다.
INSERT INTO attribute_set (target, department_id)
SELECT 'PERSONNEL', 2 FROM DUAL
WHERE @p_ok AND NOT EXISTS (SELECT 1 FROM attribute_set WHERE target = 'PERSONNEL' AND department_id = 2);

INSERT INTO attribute_def (id, target, department_id, name, kind, config, sort_order)
SELECT 1750000 + v.n, s.target, s.department_id, v.title, 'SHORT_TEXT',
       JSON_OBJECT('kind', 'SHORT_TEXT', 'description', v.help_text), v.seq
FROM (VALUES
    ROW(1, 'PERSONNEL', 2, '담당 창구', '문의가 들어오면 안내할 업무 분야', 1),
    ROW(2, 'PERSONNEL', 5, '담당 창구', '문의가 들어오면 안내할 업무 분야', 3),
    ROW(3, 'EQUIPMENT', 2, '사무 자산 분류', '공용, 교육용, 대여용 등 사용 목적', 3),
    ROW(4, 'EQUIPMENT', 5, '사무 자산 분류', '공용, 교육용, 대여용 등 사용 목적', 6)
) v(n, scope_name, dept, title, help_text, seq)
JOIN attribute_set s ON s.target = v.scope_name AND s.department_id = v.dept
WHERE @p_ok AND s.version = 0 AND s.last_revision_no = 0
  AND NOT EXISTS (SELECT 1 FROM attribute_def x WHERE x.target = s.target AND x.department_id = s.department_id
                  AND (x.name = v.title COLLATE utf8mb4_bin OR x.sort_order >= v.seq));

-- AttributeDefView와 동일한 스냅숏을 남겨 특성 관리에서 첫 판을 열 수 있게 한다.
INSERT INTO attribute_revision (id, target, department_id, revision_no, action, attribute_id, changed_by_account_id, changed_at, definitions)
SELECT d.id, d.target, d.department_id, 1, 'ADD', d.id, r.account_id, @p_now,
       (SELECT JSON_ARRAYAGG(JSON_OBJECT('id', a.id, 'departmentId', a.department_id, 'name', a.name, 'kind', a.kind,
                'sortOrder', a.sort_order, 'item', JSON_SET(a.config, '$.key', CONCAT('a', a.id), '$.title', a.name)))
        FROM attribute_def a WHERE a.department_id = d.department_id AND a.target = d.target AND a.deleted_at IS NULL)
FROM attribute_def d
JOIN role_assignment r ON r.department_id = d.department_id AND r.role_code = 'DEPT_ADMIN' AND r.active
    AND r.account_id = IF(d.department_id = 2, 108, 105)
WHERE @p_ok AND d.id BETWEEN 1750001 AND 1750004;

UPDATE attribute_set s JOIN attribute_revision rev ON rev.target = s.target AND rev.department_id = s.department_id
SET s.last_revision_no = 1, s.version = 1
WHERE @p_ok AND rev.id BETWEEN 1750001 AND 1750004 AND s.last_revision_no = 0 AND s.version = 0;

-- R__zy_plus에서 생성한 가상 인원만 대상으로 기존 메모의 담당 업무를 새 열에도 표시한다.
UPDATE personnel p JOIN attribute_def d ON d.department_id = p.department_id AND d.id IN (1750001, 1750002)
SET p.attr_values = JSON_OBJECT(CAST(d.id AS CHAR), REPLACE(REPLACE(p.memo, '[가상] ', ''), ' 담당', ''))
WHERE @p_ok AND p.id BETWEEN 83000 AND 83023 AND p.attr_values IS NULL AND p.active
  AND p.memo IN ('[가상] 문서 편집 담당', '[가상] 접수 지원 담당', '[가상] 회의실 예약 담당');

-- 사무 자산은 부서 5에만 등록한다. 상위 부서가 관리하는 설치장소 역시 하위 부서에서 고를 수 있다.
INSERT INTO location (id, department_id, name)
SELECT 1750000 + v.n, 2, v.title
FROM (VALUES ROW(1, '사내 IT센터 공용 사무실'), ROW(2, '사내 IT센터 자료실'), ROW(3, '사내 IT센터 교육실')) v(n, title)
WHERE @p_ok;

SET @p_checked = (SELECT id FROM attribute_def WHERE department_id = 5 AND target = 'EQUIPMENT' AND name = '최근 점검일' AND kind = 'DATE' AND deleted_at IS NULL);
SET @p_frequency = (SELECT id FROM attribute_def WHERE department_id = 5 AND target = 'EQUIPMENT' AND name = '사용 빈도' AND kind = 'LINEAR_SCALE' AND deleted_at IS NULL);
INSERT INTO equipment (id, name, system_name, model_name, serial_number, common_name, department_id, status, storage_location_id,
                       introduced_on, intro_project, memo, attr_values)
SELECT 1750000 + v.n, v.title, '사내 IT 업무 환경', v.model, CONCAT('PLUS-OFFICE-', LPAD(v.n, 3, '0')), v.label,
       5, v.state_code, 1750000 + v.room_no, DATE_SUB(@p_day, INTERVAL v.age_days DAY), '공용 사무 공간 개선', v.memo,
       JSON_OBJECT(CAST(@p_checked AS CHAR), DATE_FORMAT(DATE_SUB(@p_day, INTERVAL v.days_since_check DAY), '%Y-%m-%d'),
                   CAST(@p_frequency AS CHAR), v.frequency_score, '1750004', v.purpose)
FROM (VALUES
    ROW(1, '사무용 모니터', 'View-27', '문서 편집석', 'IN_USE', 1, 180, 5, 5, '공용', '신청서 편집과 문서 대조에 사용'),
    ROW(2, '사무용 모니터', 'View-24', '교육실 보조 화면', 'IN_USE', 3, 150, 3, 3, '교육용', '교육 자료와 자막 표시'),
    ROW(3, '사무용 프린터', 'Print-A4', '공용 흑백 프린터', 'IN_USE', 1, 280, 2, 5, '공용', '지난주 출력 작업 52건'),
    ROW(4, '사무용 프린터', 'Print-C4', '자료실 컬러 프린터', 'IN_USE', 2, 240, 2, 4, '공용', '지난주 출력 작업 32건'),
    ROW(5, '문서 스캐너', 'Scan-20', '신청서 스캐너', 'IN_USE', 2, 120, 6, 4, '공용', '종이 신청서 전자 문서화'),
    ROW(6, '사무용 노트북', 'Book-14', '교육 실습 1호', 'IN_USE', 3, 110, 1, 4, '교육용', '문서함 이용 교육 실습'),
    ROW(7, '사무용 노트북', 'Book-14', '교육 실습 2호', 'UNUSED', 3, 110, 1, 2, '교육용', '추가 참석자용 예비 좌석'),
    ROW(8, '사무용 노트북', 'Book-15', '공용 대여 1호', 'UNUSED', 2, 90, 4, 2, '대여용', '대여 신청서 접수 후 일정 확인')
) v(n, title, model, label, state_code, room_no, age_days, days_since_check, frequency_score, purpose, memo)
WHERE @p_ok AND @p_checked IS NOT NULL AND @p_frequency IS NOT NULL AND EXISTS (SELECT 1 FROM attribute_def WHERE id = 1750004);
