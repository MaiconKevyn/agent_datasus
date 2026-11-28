-- Dados artificiais para distinguir filtros, joins e denominadores coincidentes no extrato.
CREATE TABLE municipios(CO_MUNICIPIO_6D INTEGER, NO_MUNICIPIO VARCHAR, SG_UF VARCHAR);
INSERT INTO municipios VALUES (431490,'Porto Alegre','RS'),(410010,'Abatiá','PR'),
 (520005,'Abadia de Goiás','GO'),(310001,'Cidade A','MG'),(320001,'Cidade B','ES'),(290001,'Cidade C','BA');
CREATE TABLE hospital(CNES VARCHAR, MUNIC_MOV INTEGER);
INSERT INTO hospital VALUES ('001',310001),('002',320001),('003',290001);
CREATE TABLE sexo(SEXO INTEGER, DESCRICAO VARCHAR);
INSERT INTO sexo VALUES (1,'Masculino'),(2,'Feminino'),(3,'Feminino');
CREATE TABLE raca_cor(RACA_COR INTEGER, DESCRICAO VARCHAR);
INSERT INTO raca_cor VALUES (1,'Branca'),(2,'Preta');
CREATE TABLE internacao AS
SELECT id N_AIH, dt::DATE DT_INTER, (dt + INTERVAL 4 DAY)::DATE DT_SAIDA,
       (id%11)::INTEGER DIAS_PERM, 20.00 + (id%61)*1.25 VAL_TOT,
       CASE WHEN id%15=0 THEN NULL ELSE id%8=1 END MORTE,
       ['001','002','003'][1+id%3] CNES,
       [310001,320001,290001,900000,431490][1+id%5] MUNIC_RES,
       [1,2,3][1+id%3] SEXO, [1,2,99][1+id%3] RACA_COR,
       CASE WHEN id%11=0 THEN 'ZZZZZ' ELSE 'J10' END DIAG_PRINC
FROM (SELECT row_number() over(order by dt) id,dt
      FROM generate_series(DATE '2011-01-01', DATE '2023-12-31', INTERVAL 1 DAY) t(dt));
CREATE TABLE internacao_procedimento(id_atendimento BIGINT,N_AIH BIGINT,PROC_REA VARCHAR);
INSERT INTO internacao_procedimento VALUES
 (1,1,'0401'),(2,1,'0402'),(3,1,'0402'),(4,3,'0401'),(5,4,'A001'),(6,5,'0401'),(7,6,'0401');
CREATE TABLE socioeconomico(CO_MUNICIPIO_6D INTEGER,NU_ANO INTEGER,QT_POPULACAO BIGINT,
                           QT_LEITOS_SUS INTEGER,QT_OBITOS_INFANTIS INTEGER);
INSERT INTO socioeconomico VALUES (431490,2019,820,4,5),(431490,2020,830,3,4),
 (410010,2020,10,2,0),(410010,2019,11,3,1),(520005,2020,55,NULL,4),(520005,2021,53,2,0);
