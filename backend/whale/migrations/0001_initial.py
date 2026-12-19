"""Create the PostgreSQL Whale schema for the 27 Haniel persistence tables.

All legacy models are unmanaged by Django; this reviewed DDL snapshot owns the
schema. Existing Haniel data is never modified by this migration.
"""
from django.db import migrations

FORWARD = ['CREATE TABLE backup_email_rate_events (\n'
 '\tid SERIAL NOT NULL, \n'
 '\tkey VARCHAR(64) NOT NULL, \n'
 '\tcreated_at TIMESTAMP WITH TIME ZONE NOT NULL, \n'
 '\tCONSTRAINT pk_backup_email_rate_events PRIMARY KEY (id)\n'
 ');',
 'CREATE TABLE blog_posts (\n'
 '\tcontent TEXT NOT NULL, \n'
 '\timage_url VARCHAR(500), \n'
 '\tid SERIAL NOT NULL, \n'
 '\ttitle VARCHAR(200) NOT NULL, \n'
 '\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tCONSTRAINT pk_blog_posts PRIMARY KEY (id)\n'
 ');',
 'CREATE TABLE ip_blocks (\n'
 '\tid SERIAL NOT NULL, \n'
 '\tip VARCHAR(64) NOT NULL, \n'
 '\tkind VARCHAR(20) NOT NULL, \n'
 '\treason VARCHAR(255), \n'
 '\tblocked_until TIMESTAMP WITH TIME ZONE NOT NULL, \n'
 '\treleased_at TIMESTAMP WITH TIME ZONE, \n'
 '\treleased_by INTEGER, \n'
 '\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tCONSTRAINT pk_ip_blocks PRIMARY KEY (id)\n'
 ');',
 'CREATE TABLE job_applications (\n'
 '\tid SERIAL NOT NULL, \n'
 '\tfull_name VARCHAR(150) NOT NULL, \n'
 '\temail VARCHAR(320) NOT NULL, \n'
 '\tphone VARCHAR(50), \n'
 '\tlocation VARCHAR(150) NOT NULL, \n'
 '\tarea VARCHAR(60) NOT NULL, \n'
 '\texperience_level VARCHAR(30), \n'
 '\tlinkedin_url VARCHAR(500), \n'
 '\tgithub_url VARCHAR(500), \n'
 '\tcv_url VARCHAR(500), \n'
 '\tmotivation TEXT NOT NULL, \n'
 '\tavailability VARCHAR(30), \n'
 '\tconsent BOOLEAN NOT NULL, \n'
 '\tconsent_at TIMESTAMP WITH TIME ZONE, \n'
 "\tstatus VARCHAR(11) DEFAULT 'nueva' NOT NULL, \n"
 '\tdeleted_at TIMESTAMP WITH TIME ZONE, \n'
 '\tupdated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tCONSTRAINT pk_job_applications PRIMARY KEY (id)\n'
 ');',
 'CREATE TABLE partners (\n'
 '\tid SERIAL NOT NULL, \n'
 '\tname VARCHAR(200) NOT NULL, \n'
 '\tlogo_url VARCHAR(500), \n'
 '\tindustry VARCHAR(120) NOT NULL, \n'
 '\tupdated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tCONSTRAINT pk_partners PRIMARY KEY (id)\n'
 ');',
 'CREATE TABLE portfolio_items (\n'
 '\tdescription TEXT NOT NULL, \n'
 "\tstatus VARCHAR(11) DEFAULT 'en_progreso' NOT NULL, \n"
 '\tclient_name VARCHAR(200), \n'
 '\tproject_url VARCHAR(500), \n'
 '\tlogo_url VARCHAR(1000), \n'
 "\tposition INTEGER DEFAULT '0' NOT NULL, \n"
 '\tstyle JSONB NOT NULL, \n'
 '\tblocks JSONB NOT NULL, \n'
 '\tid SERIAL NOT NULL, \n'
 '\ttitle VARCHAR(200) NOT NULL, \n'
 '\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tCONSTRAINT pk_portfolio_items PRIMARY KEY (id)\n'
 ');',
 'CREATE TABLE services (\n'
 '\tdescription TEXT NOT NULL, \n'
 '\timage_url VARCHAR(500), \n'
 '\tid SERIAL NOT NULL, \n'
 '\ttitle VARCHAR(200) NOT NULL, \n'
 '\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tCONSTRAINT pk_services PRIMARY KEY (id)\n'
 ');',
 'CREATE TABLE users (\n'
 '\tid SERIAL NOT NULL, \n'
 '\temail VARCHAR(255) NOT NULL, \n'
 '\thashed_password VARCHAR(255) NOT NULL, \n'
 '\tfirst_name VARCHAR(75), \n'
 '\tlast_name VARCHAR(75), \n'
 "\trole VARCHAR(10) DEFAULT 'USER' NOT NULL, \n"
 '\tCONSTRAINT pk_users PRIMARY KEY (id)\n'
 ');',
 'CREATE TABLE agile_projects (\n'
 '\tid SERIAL NOT NULL, \n'
 '\tkey VARCHAR(10) NOT NULL, \n'
 '\tname VARCHAR(140) NOT NULL, \n'
 "\tdescription TEXT DEFAULT '' NOT NULL, \n"
 "\tstatus VARCHAR(16) DEFAULT 'ACTIVE' NOT NULL, \n"
 "\tsprint_length_weeks INTEGER DEFAULT '2' NOT NULL, \n"
 '\towner_id INTEGER NOT NULL, \n'
 '\tupdated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tCONSTRAINT pk_agile_projects PRIMARY KEY (id), \n'
 '\tCONSTRAINT uq_agile_projects_key UNIQUE (key), \n'
 '\tCONSTRAINT ck_agile_projects_valid_sprint_length CHECK (sprint_length_weeks BETWEEN 1 AND 4), \n'
 "\tCONSTRAINT ck_agile_projects_valid_status CHECK (status IN ('ACTIVE', 'ARCHIVED')), \n"
 '\tCONSTRAINT fk_agile_projects_owner_id_users FOREIGN KEY(owner_id) REFERENCES users (id) ON DELETE '
 'RESTRICT\n'
 ');',
 'CREATE TABLE audit_logs (\n'
 '\tid SERIAL NOT NULL, \n'
 '\tuser_id INTEGER, \n'
 '\tuser_email VARCHAR(255), \n'
 '\tuser_role VARCHAR(20), \n'
 '\taction VARCHAR(40) NOT NULL, \n'
 '\tentity VARCHAR(60), \n'
 '\tentity_id VARCHAR(40), \n'
 '\tentity_label VARCHAR(255), \n'
 '\tchanges JSONB, \n'
 '\tip VARCHAR(64), \n'
 '\tmethod VARCHAR(10), \n'
 '\tpath VARCHAR(300), \n'
 '\tdetail TEXT, \n'
 '\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tCONSTRAINT pk_audit_logs PRIMARY KEY (id), \n'
 '\tCONSTRAINT fk_audit_logs_user_id_users FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL\n'
 ');',
 'CREATE TABLE backup_email_challenges (\n'
 '\tuser_id INTEGER NOT NULL, \n'
 '\temail VARCHAR(255) NOT NULL, \n'
 '\tpurpose VARCHAR(30) NOT NULL, \n'
 '\tnonce VARCHAR(32) NOT NULL, \n'
 '\tcode_digest VARCHAR(64) NOT NULL, \n'
 '\texpires_at TIMESTAMP WITH TIME ZONE NOT NULL, \n'
 '\tsent_at TIMESTAMP WITH TIME ZONE NOT NULL, \n'
 '\tattempts INTEGER NOT NULL, \n'
 '\tCONSTRAINT pk_backup_email_challenges PRIMARY KEY (user_id), \n'
 '\tCONSTRAINT ck_backup_email_challenges_nonnegative_attempts CHECK (attempts >= 0), \n'
 '\tCONSTRAINT fk_backup_email_challenges_user_id_users FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE '
 'CASCADE\n'
 ');',
 'CREATE TABLE backup_emails (\n'
 '\tuser_id INTEGER NOT NULL, \n'
 '\temail VARCHAR(255) NOT NULL, \n'
 '\tverified_at TIMESTAMP WITH TIME ZONE NOT NULL, \n'
 '\tCONSTRAINT pk_backup_emails PRIMARY KEY (user_id), \n'
 '\tCONSTRAINT fk_backup_emails_user_id_users FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE '
 'CASCADE, \n'
 '\tCONSTRAINT uq_backup_emails_email UNIQUE (email)\n'
 ');',
 'CREATE TABLE client_orders (\n'
 '\tid SERIAL NOT NULL, \n'
 '\tuser_id INTEGER, \n'
 '\tcompany_name VARCHAR(200) NOT NULL, \n'
 '\tcontact_name VARCHAR(200) NOT NULL, \n'
 '\tcontact_email VARCHAR(320) NOT NULL, \n'
 '\tcontact_phone VARCHAR(50), \n'
 '\tindustry VARCHAR(120) NOT NULL, \n'
 '\tproblem_description TEXT NOT NULL, \n'
 '\tregret_requested_at TIMESTAMP WITH TIME ZONE, \n'
 '\tregret_code VARCHAR(40), \n'
 "\tstatus VARCHAR(11) DEFAULT 'nuevo' NOT NULL, \n"
 '\tdeleted_at TIMESTAMP WITH TIME ZONE, \n'
 '\tupdated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tCONSTRAINT pk_client_orders PRIMARY KEY (id), \n'
 '\tCONSTRAINT fk_client_orders_user_id_users FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL\n'
 ');',
 'CREATE TABLE portfolio_media (\n'
 '\tid SERIAL NOT NULL, \n'
 '\titem_id INTEGER NOT NULL, \n'
 '\turl VARCHAR(1000) NOT NULL, \n'
 "\tmedia_type VARCHAR(5) DEFAULT 'image' NOT NULL, \n"
 '\tcaption VARCHAR(300), \n'
 '\tpublic_id VARCHAR(300), \n'
 "\tposition INTEGER DEFAULT '0' NOT NULL, \n"
 '\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tCONSTRAINT pk_portfolio_media PRIMARY KEY (id), \n'
 '\tCONSTRAINT fk_portfolio_media_item_id_portfolio_items FOREIGN KEY(item_id) REFERENCES portfolio_items '
 '(id) ON DELETE CASCADE\n'
 ');',
 'CREATE TABLE prompt_templates (\n'
 '\tid SERIAL NOT NULL, \n'
 '\ttitle VARCHAR(255) NOT NULL, \n'
 '\tcontent TEXT NOT NULL, \n'
 '\tcategory VARCHAR(120) NOT NULL, \n'
 "\ttags JSONB DEFAULT '[]' NOT NULL, \n"
 '\tauthor_id INTEGER NOT NULL, \n'
 '\tupdated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tCONSTRAINT pk_prompt_templates PRIMARY KEY (id), \n'
 '\tCONSTRAINT fk_prompt_templates_author_id_users FOREIGN KEY(author_id) REFERENCES users (id) ON DELETE '
 'CASCADE\n'
 ');',
 'CREATE TABLE support_tickets (\n'
 '\tid SERIAL NOT NULL, \n'
 '\tuser_id INTEGER NOT NULL, \n'
 '\ttitle VARCHAR(200) NOT NULL, \n'
 "\tstatus VARCHAR(10) DEFAULT 'abierto' NOT NULL, \n"
 '\tlast_message_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tfirst_response_at TIMESTAMP WITH TIME ZONE, \n'
 '\tupdated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tCONSTRAINT pk_support_tickets PRIMARY KEY (id), \n'
 '\tCONSTRAINT fk_support_tickets_user_id_users FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE '
 'CASCADE\n'
 ');',
 'CREATE TABLE tickets (\n'
 '\tid SERIAL NOT NULL, \n'
 '\tuser_id INTEGER NOT NULL, \n'
 '\ttitle VARCHAR(200) NOT NULL, \n'
 '\tdescription TEXT NOT NULL, \n'
 "\tstatus VARCHAR(16) DEFAULT 'PENDING' NOT NULL, \n"
 '\testimated_cost FLOAT, \n'
 '\tupdated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tCONSTRAINT pk_tickets PRIMARY KEY (id), \n'
 '\tCONSTRAINT fk_tickets_user_id_users FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE\n'
 ');',
 'CREATE TABLE agile_memberships (\n'
 '\tid SERIAL NOT NULL, \n'
 '\tproject_id INTEGER NOT NULL, \n'
 '\tuser_id INTEGER NOT NULL, \n'
 '\trole VARCHAR(20) NOT NULL, \n'
 '\tjoined_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tCONSTRAINT pk_agile_memberships PRIMARY KEY (id), \n'
 '\tCONSTRAINT uq_agile_memberships_project_user UNIQUE (project_id, user_id), \n'
 "\tCONSTRAINT ck_agile_memberships_valid_role CHECK (role IN ('SCRUM_MASTER', 'PRODUCT_OWNER', 'DEVELOPER', "
 "'OBSERVER')), \n"
 '\tCONSTRAINT fk_agile_memberships_project_id_agile_projects FOREIGN KEY(project_id) REFERENCES '
 'agile_projects (id) ON DELETE CASCADE, \n'
 '\tCONSTRAINT fk_agile_memberships_user_id_users FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE '
 'CASCADE\n'
 ');',
 'CREATE TABLE agile_sprints (\n'
 '\tid SERIAL NOT NULL, \n'
 '\tproject_id INTEGER NOT NULL, \n'
 '\tname VARCHAR(120) NOT NULL, \n'
 "\tgoal TEXT DEFAULT '' NOT NULL, \n"
 '\tstart_date DATE NOT NULL, \n'
 '\tend_date DATE NOT NULL, \n'
 "\tstatus VARCHAR(16) DEFAULT 'PLANNED' NOT NULL, \n"
 '\tcreated_by_id INTEGER NOT NULL, \n'
 '\tcompleted_at TIMESTAMP WITH TIME ZONE, \n'
 '\tupdated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tCONSTRAINT pk_agile_sprints PRIMARY KEY (id), \n'
 "\tCONSTRAINT ck_agile_sprints_valid_status CHECK (status IN ('PLANNED', 'ACTIVE', 'COMPLETED')), \n"
 '\tCONSTRAINT ck_agile_sprints_valid_date_range CHECK (end_date > start_date), \n'
 '\tCONSTRAINT uq_agile_sprints_project_name UNIQUE (project_id, name), \n'
 '\tCONSTRAINT ck_agile_sprints_whole_weeks CHECK ((end_date - start_date + 1) IN (7, 14, 21, 28)), \n'
 '\tCONSTRAINT fk_agile_sprints_project_id_agile_projects FOREIGN KEY(project_id) REFERENCES agile_projects '
 '(id) ON DELETE CASCADE, \n'
 '\tCONSTRAINT fk_agile_sprints_created_by_id_users FOREIGN KEY(created_by_id) REFERENCES users (id) ON '
 'DELETE RESTRICT\n'
 ');',
 'CREATE TABLE email_outbox (\n'
 '\tid SERIAL NOT NULL, \n'
 '\tdedupe_key VARCHAR(120) NOT NULL, \n'
 '\tevent_type VARCHAR(60) NOT NULL, \n'
 '\torder_id INTEGER, \n'
 '\trecipient VARCHAR(320) NOT NULL, \n'
 '\tpayload JSONB NOT NULL, \n'
 "\tstatus VARCHAR(16) DEFAULT 'PENDING' NOT NULL, \n"
 "\tattempts INTEGER DEFAULT '0' NOT NULL, \n"
 '\tnext_attempt_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tsent_at TIMESTAMP WITH TIME ZONE, \n'
 '\tlast_alerted_at TIMESTAMP WITH TIME ZONE, \n'
 '\tlast_error TEXT, \n'
 '\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tCONSTRAINT pk_email_outbox PRIMARY KEY (id), \n'
 '\tCONSTRAINT uq_email_outbox_dedupe_key UNIQUE (dedupe_key), \n'
 '\tCONSTRAINT fk_email_outbox_order_id_client_orders FOREIGN KEY(order_id) REFERENCES client_orders (id) ON '
 'DELETE SET NULL\n'
 ');',
 'CREATE TABLE support_messages (\n'
 '\tid SERIAL NOT NULL, \n'
 '\tticket_id INTEGER NOT NULL, \n'
 '\tsender_id INTEGER NOT NULL, \n'
 '\tcontent TEXT NOT NULL, \n'
 '\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tCONSTRAINT pk_support_messages PRIMARY KEY (id), \n'
 '\tCONSTRAINT ck_support_messages_content_length CHECK (char_length(content) <= 2000 AND '
 'char_length(btrim(content)) > 0), \n'
 '\tCONSTRAINT fk_support_messages_ticket_id_support_tickets FOREIGN KEY(ticket_id) REFERENCES '
 'support_tickets (id) ON DELETE CASCADE, \n'
 '\tCONSTRAINT fk_support_messages_sender_id_users FOREIGN KEY(sender_id) REFERENCES users (id)\n'
 ');',
 'CREATE TABLE ticket_comments (\n'
 '\tid SERIAL NOT NULL, \n'
 '\tticket_id INTEGER NOT NULL, \n'
 '\tauthor_id INTEGER NOT NULL, \n'
 '\tcontent TEXT NOT NULL, \n'
 '\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tCONSTRAINT pk_ticket_comments PRIMARY KEY (id), \n'
 '\tCONSTRAINT fk_ticket_comments_ticket_id_tickets FOREIGN KEY(ticket_id) REFERENCES tickets (id) ON DELETE '
 'CASCADE, \n'
 '\tCONSTRAINT fk_ticket_comments_author_id_users FOREIGN KEY(author_id) REFERENCES users (id)\n'
 ');',
 'CREATE TABLE ticket_updates (\n'
 '\tid SERIAL NOT NULL, \n'
 '\tticket_id INTEGER NOT NULL, \n'
 '\tauthor_id INTEGER NOT NULL, \n'
 '\tprevious_status VARCHAR(16), \n'
 '\tnew_status VARCHAR(16) NOT NULL, \n'
 '\tmessage TEXT NOT NULL, \n'
 '\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tCONSTRAINT pk_ticket_updates PRIMARY KEY (id), \n'
 '\tCONSTRAINT fk_ticket_updates_ticket_id_tickets FOREIGN KEY(ticket_id) REFERENCES tickets (id) ON DELETE '
 'CASCADE, \n'
 '\tCONSTRAINT fk_ticket_updates_author_id_users FOREIGN KEY(author_id) REFERENCES users (id)\n'
 ');',
 'CREATE TABLE agile_work_items (\n'
 '\tid SERIAL NOT NULL, \n'
 '\tproject_id INTEGER NOT NULL, \n'
 '\tkey VARCHAR(24) NOT NULL, \n'
 '\ttitle VARCHAR(240) NOT NULL, \n'
 "\tdescription TEXT DEFAULT '' NOT NULL, \n"
 "\tacceptance_criteria TEXT DEFAULT '' NOT NULL, \n"
 "\titem_type VARCHAR(16) DEFAULT 'STORY' NOT NULL, \n"
 "\tstatus VARCHAR(16) DEFAULT 'TODO' NOT NULL, \n"
 "\tpriority VARCHAR(16) DEFAULT 'MEDIUM' NOT NULL, \n"
 '\tassigned_role VARCHAR(20), \n'
 '\testimate_points INTEGER, \n'
 "\torder_index INTEGER DEFAULT '0' NOT NULL, \n"
 '\tproject_epic_id INTEGER, \n'
 '\tassignee_id INTEGER, \n'
 '\tsprint_id INTEGER, \n'
 '\tdue_date DATE, \n'
 '\tcreated_by_id INTEGER NOT NULL, \n'
 "\tis_archived BOOLEAN DEFAULT 'false' NOT NULL, \n"
 '\tcompleted_at TIMESTAMP WITH TIME ZONE, \n'
 '\tupdated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tCONSTRAINT pk_agile_work_items PRIMARY KEY (id), \n'
 '\tCONSTRAINT uq_agile_work_items_project_key UNIQUE (project_id, key), \n'
 "\tCONSTRAINT ck_agile_work_items_valid_item_type CHECK (item_type IN ('EPIC', 'STORY', 'TASK', 'BUG', "
 "'SUBTASK')), \n"
 "\tCONSTRAINT ck_agile_work_items_valid_status CHECK (status IN ('TODO', 'IN_PROGRESS', 'IN_REVIEW', "
 "'DONE', 'BLOCKED')), \n"
 "\tCONSTRAINT ck_agile_work_items_valid_priority CHECK (priority IN ('LOW', 'MEDIUM', 'HIGH', 'URGENT')), \n"
 '\tCONSTRAINT ck_agile_work_items_valid_assigned_role CHECK (assigned_role IS NULL OR assigned_role IN '
 "('SCRUM_MASTER', 'PRODUCT_OWNER', 'DEVELOPER')), \n"
 '\tCONSTRAINT ck_agile_work_items_nonnegative_estimate CHECK (estimate_points IS NULL OR estimate_points >= '
 '0), \n'
 '\tCONSTRAINT fk_agile_work_items_project_id_agile_projects FOREIGN KEY(project_id) REFERENCES '
 'agile_projects (id) ON DELETE CASCADE, \n'
 '\tCONSTRAINT fk_agile_work_items_project_epic_id_agile_work_items FOREIGN KEY(project_epic_id) REFERENCES '
 'agile_work_items (id) ON DELETE SET NULL, \n'
 '\tCONSTRAINT fk_agile_work_items_assignee_id_users FOREIGN KEY(assignee_id) REFERENCES users (id) ON '
 'DELETE SET NULL, \n'
 '\tCONSTRAINT fk_agile_work_items_sprint_id_agile_sprints FOREIGN KEY(sprint_id) REFERENCES agile_sprints '
 '(id) ON DELETE SET NULL, \n'
 '\tCONSTRAINT fk_agile_work_items_created_by_id_users FOREIGN KEY(created_by_id) REFERENCES users (id) ON '
 'DELETE RESTRICT\n'
 ');',
 'CREATE TABLE agile_sprint_items (\n'
 '\tid SERIAL NOT NULL, \n'
 '\tsprint_id INTEGER NOT NULL, \n'
 '\twork_item_id INTEGER NOT NULL, \n'
 '\testimate_points_snapshot INTEGER, \n'
 '\toutcome VARCHAR(24), \n'
 '\tadded_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tclosed_at TIMESTAMP WITH TIME ZONE, \n'
 '\tCONSTRAINT pk_agile_sprint_items PRIMARY KEY (id), \n'
 '\tCONSTRAINT uq_agile_sprint_items_sprint_item UNIQUE (sprint_id, work_item_id), \n'
 '\tCONSTRAINT fk_agile_sprint_items_sprint_id_agile_sprints FOREIGN KEY(sprint_id) REFERENCES agile_sprints '
 '(id) ON DELETE CASCADE, \n'
 '\tCONSTRAINT fk_agile_sprint_items_work_item_id_agile_work_items FOREIGN KEY(work_item_id) REFERENCES '
 'agile_work_items (id) ON DELETE CASCADE\n'
 ');',
 'CREATE TABLE agile_work_item_comments (\n'
 '\tid SERIAL NOT NULL, \n'
 '\tproject_id INTEGER NOT NULL, \n'
 '\twork_item_id INTEGER NOT NULL, \n'
 '\tauthor_id INTEGER NOT NULL, \n'
 '\tcontent TEXT NOT NULL, \n'
 '\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tupdated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tCONSTRAINT pk_agile_work_item_comments PRIMARY KEY (id), \n'
 '\tCONSTRAINT fk_agile_work_item_comments_project_id_agile_projects FOREIGN KEY(project_id) REFERENCES '
 'agile_projects (id) ON DELETE CASCADE, \n'
 '\tCONSTRAINT fk_agile_work_item_comments_work_item_id_agile_work_items FOREIGN KEY(work_item_id) '
 'REFERENCES agile_work_items (id) ON DELETE CASCADE, \n'
 '\tCONSTRAINT fk_agile_work_item_comments_author_id_users FOREIGN KEY(author_id) REFERENCES users (id) ON '
 'DELETE RESTRICT\n'
 ');',
 'CREATE TABLE agile_work_item_history (\n'
 '\tid SERIAL NOT NULL, \n'
 '\tproject_id INTEGER NOT NULL, \n'
 '\twork_item_id INTEGER NOT NULL, \n'
 '\tactor_id INTEGER NOT NULL, \n'
 '\tfield_name VARCHAR(40) NOT NULL, \n'
 '\told_value TEXT, \n'
 '\tnew_value TEXT, \n'
 '\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n'
 '\tCONSTRAINT pk_agile_work_item_history PRIMARY KEY (id), \n'
 '\tCONSTRAINT fk_agile_work_item_history_project_id_agile_projects FOREIGN KEY(project_id) REFERENCES '
 'agile_projects (id) ON DELETE CASCADE, \n'
 '\tCONSTRAINT fk_agile_work_item_history_work_item_id_agile_work_items FOREIGN KEY(work_item_id) REFERENCES '
 'agile_work_items (id) ON DELETE CASCADE, \n'
 '\tCONSTRAINT fk_agile_work_item_history_actor_id_users FOREIGN KEY(actor_id) REFERENCES users (id) ON '
 'DELETE RESTRICT\n'
 ');',
 'CREATE INDEX ix_backup_email_rate_events_created_at ON backup_email_rate_events (created_at);',
 'CREATE INDEX ix_backup_rate_key_time ON backup_email_rate_events (key, created_at);',
 'CREATE INDEX ix_ip_blocks_blocked_until ON ip_blocks (blocked_until);',
 'CREATE INDEX ix_ip_blocks_ip ON ip_blocks (ip);',
 'CREATE INDEX ix_job_applications_status ON job_applications (status);',
 'CREATE INDEX ix_job_applications_deleted_at ON job_applications (deleted_at);',
 'CREATE INDEX ix_portfolio_items_position ON portfolio_items (position);',
 'CREATE UNIQUE INDEX ix_users_email ON users (email);',
 'CREATE INDEX ix_audit_logs_entity ON audit_logs (entity);',
 'CREATE INDEX ix_audit_logs_action ON audit_logs (action);',
 'CREATE INDEX ix_audit_logs_user_id ON audit_logs (user_id);',
 'CREATE INDEX ix_audit_logs_user_email ON audit_logs (user_email);',
 'CREATE INDEX ix_audit_logs_created_at_id ON audit_logs (created_at, id);',
 'CREATE INDEX ix_backup_email_challenges_expires_at ON backup_email_challenges (expires_at);',
 'CREATE UNIQUE INDEX ix_client_orders_regret_code ON client_orders (regret_code);',
 'CREATE INDEX ix_client_orders_user_id ON client_orders (user_id);',
 'CREATE INDEX ix_client_orders_status ON client_orders (status);',
 'CREATE INDEX ix_client_orders_deleted_at ON client_orders (deleted_at);',
 'CREATE INDEX ix_portfolio_media_item_id ON portfolio_media (item_id);',
 'CREATE INDEX ix_prompt_templates_category ON prompt_templates (category);',
 'CREATE INDEX ix_support_tickets_status ON support_tickets (status);',
 'CREATE INDEX ix_support_tickets_user_id ON support_tickets (user_id);',
 'CREATE INDEX ix_tickets_user_id ON tickets (user_id);',
 'CREATE INDEX ix_tickets_status ON tickets (status);',
 'CREATE INDEX ix_agile_memberships_project_id ON agile_memberships (project_id);',
 'CREATE INDEX ix_agile_memberships_user_id ON agile_memberships (user_id);',
 'CREATE UNIQUE INDEX uq_agile_sprints_one_active_per_project ON agile_sprints (project_id) WHERE status = '
 "'ACTIVE';",
 'CREATE INDEX ix_agile_sprints_project_id ON agile_sprints (project_id);',
 'CREATE INDEX ix_agile_sprints_project_dates ON agile_sprints (project_id, start_date, end_date);',
 'CREATE INDEX ix_email_outbox_status_next_attempt ON email_outbox (status, next_attempt_at);',
 'CREATE INDEX ix_email_outbox_event_type ON email_outbox (event_type);',
 'CREATE INDEX ix_email_outbox_order_id ON email_outbox (order_id);',
 'CREATE INDEX ix_support_messages_ticket_id ON support_messages (ticket_id);',
 'CREATE INDEX ix_ticket_comments_ticket_id ON ticket_comments (ticket_id);',
 'CREATE INDEX ix_ticket_updates_ticket_id ON ticket_updates (ticket_id);',
 'CREATE INDEX ix_agile_work_items_project_type ON agile_work_items (project_id, item_type);',
 'CREATE INDEX ix_agile_work_items_project_sprint ON agile_work_items (project_id, sprint_id);',
 'CREATE INDEX ix_agile_work_items_project_status ON agile_work_items (project_id, status);',
 'CREATE INDEX ix_agile_work_items_project_epic ON agile_work_items (project_id, project_epic_id);',
 'CREATE INDEX ix_agile_sprint_items_sprint_id ON agile_sprint_items (sprint_id);',
 'CREATE INDEX ix_agile_sprint_items_work_item_id ON agile_sprint_items (work_item_id);',
 'CREATE INDEX ix_agile_work_item_comments_project_id ON agile_work_item_comments (project_id);',
 'CREATE INDEX ix_agile_work_item_comments_work_item_id ON agile_work_item_comments (work_item_id);',
 'CREATE INDEX ix_agile_work_item_history_project_id ON agile_work_item_history (project_id);',
 'CREATE INDEX ix_agile_work_item_history_work_item_id ON agile_work_item_history (work_item_id);',
 'CREATE TABLE security_rate_events (id SERIAL PRIMARY KEY, scope VARCHAR(40) NOT NULL, subject_hash '
 'VARCHAR(64) NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT now());',
 'CREATE INDEX ix_sec_rate_subject_time ON security_rate_events (scope, subject_hash, created_at);']
REVERSE = ['DROP TABLE IF EXISTS security_rate_events;',
 'DROP TABLE IF EXISTS "agile_work_item_history";',
 'DROP TABLE IF EXISTS "agile_work_item_comments";',
 'DROP TABLE IF EXISTS "agile_sprint_items";',
 'DROP TABLE IF EXISTS "agile_work_items";',
 'DROP TABLE IF EXISTS "ticket_updates";',
 'DROP TABLE IF EXISTS "ticket_comments";',
 'DROP TABLE IF EXISTS "support_messages";',
 'DROP TABLE IF EXISTS "email_outbox";',
 'DROP TABLE IF EXISTS "agile_sprints";',
 'DROP TABLE IF EXISTS "agile_memberships";',
 'DROP TABLE IF EXISTS "tickets";',
 'DROP TABLE IF EXISTS "support_tickets";',
 'DROP TABLE IF EXISTS "prompt_templates";',
 'DROP TABLE IF EXISTS "portfolio_media";',
 'DROP TABLE IF EXISTS "client_orders";',
 'DROP TABLE IF EXISTS "backup_emails";',
 'DROP TABLE IF EXISTS "backup_email_challenges";',
 'DROP TABLE IF EXISTS "audit_logs";',
 'DROP TABLE IF EXISTS "agile_projects";',
 'DROP TABLE IF EXISTS "users";',
 'DROP TABLE IF EXISTS "services";',
 'DROP TABLE IF EXISTS "portfolio_items";',
 'DROP TABLE IF EXISTS "partners";',
 'DROP TABLE IF EXISTS "job_applications";',
 'DROP TABLE IF EXISTS "ip_blocks";',
 'DROP TABLE IF EXISTS "blog_posts";',
 'DROP TABLE IF EXISTS "backup_email_rate_events";']

class Migration(migrations.Migration):
    initial = True
    dependencies = [ ]
    operations = [migrations.RunSQL(sql=FORWARD, reverse_sql=REVERSE)]
