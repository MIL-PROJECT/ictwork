-- 처리 건당 최근 실행 하나만 반영 가능. 대기 중에는 decision이 NULL이다.
CREATE TABLE ai_review_run (
    work_item_id BIGINT NOT NULL,
    run_id VARCHAR(36) NOT NULL,
    item_version BIGINT NOT NULL,
    reviewer_id BIGINT NOT NULL,
    decision VARCHAR(10) NULL,
    PRIMARY KEY (work_item_id),
    UNIQUE KEY uq_ai_review_run_id (run_id),
    FOREIGN KEY (work_item_id) REFERENCES work_item(id),
    FOREIGN KEY (reviewer_id) REFERENCES account(id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;

-- 실행의 교체·소비 후에도 이력은 남긴다. 생성 근거는 민감 구절을 거른 짧은 발췌만 남긴다.
CREATE TABLE ai_review_event (
    id BIGINT NOT NULL AUTO_INCREMENT,
    work_item_id BIGINT NOT NULL,
    item_version BIGINT NOT NULL,
    run_id VARCHAR(36) NULL,
    event_action VARCHAR(10) NOT NULL,
    occurred_at DATETIME(6) NOT NULL,
    actor_id BIGINT NOT NULL,
    actor_name VARCHAR(50) NOT NULL,
    note VARCHAR(1000) NOT NULL,
    decision VARCHAR(10) NULL,
    priority VARCHAR(10) NULL,
    PRIMARY KEY (id),
    KEY ix_ai_review_event_item (work_item_id, id),
    FOREIGN KEY (work_item_id) REFERENCES work_item(id),
    FOREIGN KEY (actor_id) REFERENCES account(id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;
