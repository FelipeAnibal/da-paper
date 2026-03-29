-- Tabela para Bibliotecas
CREATE TABLE public.biblioteca (
    cd_bib INTEGER,
    nm_bib TEXT,
    tipo TEXT,
    cd_mun INTEGER, -- Código do Município
    cd_dist INTEGER,
    cd_bairro INTEGER,
    cd_uf INTEGER, -- Código da UF (Estado)
    cd_regia INTEGER, -- Código da Região
    nm_bairro TEXT,
    logradouro TEXT,
    num TEXT,
    compl TEXT,
    bairro TEXT,
    cep TEXT,
    telefone TEXT,
    email TEXT,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    geometry public.geometry
);

-- Tabela para Centros Pop
CREATE TABLE public.centro_pop (
    nu_identif BIGINT,
    q0_1 TEXT,
    tipo_log TEXT,
    logradouro TEXT,
    num TEXT,
    compl TEXT,
    bairro TEXT,
    cep TEXT,
    cd_mun INTEGER, -- Código do Município
    nm_mun TEXT,
    uf TEXT,
    "end" TEXT,
    tipo_geo TEXT,
    fonte_geo TEXT,
    geometry public.geometry
);

-- Tabela para CRAS
CREATE TABLE public.cras (
    nu_identif BIGINT,
    q01 TEXT,
    tipo_log TEXT,
    logradouro TEXT,
    num TEXT,
    compl TEXT,
    bairro TEXT,
    cep TEXT,
    cd_mun INTEGER, -- Código do Município
    nm_mun TEXT,
    uf TEXT,
    "end" TEXT,
    tipo_geo TEXT,
    fonte_geo TEXT,
    geometry public.geometry
);

-- Tabela para CREAS
CREATE TABLE public.creas (
    ibge INTEGER, -- Código IBGE
    nu_identif BIGINT,
    q0_1 TEXT,
    tipo_log TEXT,
    logradouro TEXT,
    num TEXT,
    compl TEXT,
    bairro TEXT,
    cep TEXT,
    cd_mun INTEGER, -- Código do Município
    nm_mun TEXT,
    uf TEXT,
    "end" TEXT,
    tipo_geo TEXT,
    geometry public.geometry
);

-- Tabela para Distritos
CREATE TABLE public.distrito (
    cd_regia INTEGER, -- Código da Região
    cd_uf INTEGER, -- Código da UF (Estado)
    cd_mun INTEGER, -- Código do Município
    cd_dist INTEGER, -- Código do Distrito
    cd_rgint INTEGER, -- Código da região intermediária
    cd_rgi INTEGER, -- Código da região imediata
    geometry public.geometry
);

-- Tabela para Escolas
CREATE TABLE public.escola (
    cd_escola INTEGER, -- Código da Escola
    cd_uf INTEGER, -- Código da UF (Estado)
    cd_mun INTEGER, -- Código do Município
    cd_dist INTEGER,
    nm_escola TEXT,
    tp_depende INTEGER, -- Dependência Administrativa
    tp_localiz INTEGER, -- Localização (1-Urbana, 2-Rural)
    tp_local_1 INTEGER, -- Localização Diferenciada
    ds_enderec TEXT,
    ds_complem TEXT,
    nm_bairro TEXT,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    geometry public.geometry
);

-- Tabela para Microdados da Educação Básica
CREATE TABLE public.microdados_ed_basica (
    cd_escola INTEGER, -- Código da Escola
    tp_dependencia SMALLINT, -- Dependência administrativa da escola (1 - Federal, 2 - Estadual, 3 - Municipal, 4 - Privada)
    tp_categoria_escola_privada SMALLINT, -- Categoria da escola privada (1 - Particular, 2 - Comunitária, 3 - Confessional, 4 - Filantrópica)
    tp_localizacao SMALLINT, -- Localização da escola (1 - Urbana, 2 - Rural)
    tp_localizacao_diferenciada SMALLINT, -- Localização diferenciada da escola (0 - Não tem localização diferenciada, 1 - Área de assentamento, 2 - Terra indígena, 3 - Quilombos)
    nu_ddd TEXT,
    nu_telefone TEXT,
    tp_situacao_funcionamento SMALLINT, -- Situação de funcionamento da escola (1 - Em atividade, 2 - Paralisada, 3 - Extinta (ano do Censo), 4 - Extinta em anos anteriores)
    in_vinculo_seguranca_publica SMALLINT,
    in_vinculo_secretaria_saude SMALLINT,
    in_poder_publico_parceria SMALLINT,
    tp_ocupacao_predio_escolar SMALLINT, -- Tipo de ocupação do prédio escolar (1 - Próprio, 2 - Alugado, 3 - Cedido)
    in_agua_potavel SMALLINT,
    in_agua_poco_artesiano SMALLINT,
    in_agua_cacimba SMALLINT,
    in_agua_fonte_rio SMALLINT,
    in_agua_inexistente SMALLINT,
    in_agua_carro_pipa SMALLINT,
    in_energia_rede_publica SMALLINT,
    in_energia_gerador_fossil SMALLINT,
    in_energia_renovavel SMALLINT,
    in_energia_inexistente SMALLINT,
    in_esgoto_rede_publica SMALLINT,
    in_esgoto_fossa_septica SMALLINT,
    in_esgoto_fossa_comum SMALLINT,
    in_esgoto_fossa SMALLINT,
    in_esgoto_inexistente SMALLINT,
    in_lixo_servico_coleta SMALLINT,
    in_lixo_queima SMALLINT,
    in_lixo_enterra SMALLINT,
    in_lixo_destino_final_publico SMALLINT,
    in_lixo_descarta_outra_area SMALLINT,
    in_tratamento_lixo_separacao SMALLINT,
    in_tratamento_lixo_reutiliza SMALLINT,
    in_tratamento_lixo_reciclagem SMALLINT,
    in_tratamento_lixo_inexistente SMALLINT,
    in_almoxarifado SMALLINT,
    in_area_verde SMALLINT,
    in_area_plantio SMALLINT,
    in_auditorio SMALLINT,
    in_banheiro SMALLINT,
    in_banheiro_ei SMALLINT,
    in_banheiro_pne SMALLINT,
    in_banheiro_funcionarios SMALLINT,
    in_banheiro_chuveiro SMALLINT,
    in_biblioteca SMALLINT,
    in_biblioteca_sala_leitura SMALLINT,
    in_cozinha SMALLINT,
    in_despensa SMALLINT,
    in_dormitorio_aluno SMALLINT,
    in_dormitorio_professor SMALLINT,
    in_laboratorio_ciencias SMALLINT,
    in_laboratorio_informatica SMALLINT,
    in_laboratorio_educ_prof SMALLINT,
    in_patio_coberto SMALLINT,
    in_patio_descoberto SMALLINT,
    in_parque_infantil SMALLINT,
    in_piscina SMALLINT,
    in_quadra_esportes SMALLINT,
    in_quadra_esportes_coberta SMALLINT,
    in_quadra_esportes_descoberta SMALLINT,
    in_refeitorio SMALLINT,
    in_sala_atelie_artes SMALLINT,
    in_sala_musica_coral SMALLINT,
    in_sala_estudio_danca SMALLINT,
    in_sala_multiuso SMALLINT,
    in_sala_diretoria SMALLINT,
    in_sala_leitura SMALLINT,
    in_sala_professor SMALLINT,
    in_sala_repouso_aluno SMALLINT,
    in_sala_atendimento_especial SMALLINT,
    in_terreirao SMALLINT,
    in_viveiro SMALLINT,
    in_acessibilidade_corrimao SMALLINT,
    in_acessibilidade_elevador SMALLINT,
    in_acessibilidade_pisos_tateis SMALLINT,
    in_acessibilidade_vao_livre SMALLINT,
    in_acessibilidade_rampas SMALLINT,
    in_acessibilidade_sinal_sonoro SMALLINT,
    in_acessibilidade_sinal_tatil SMALLINT,
    in_acessibilidade_sinal_visual SMALLINT,
    in_acessibilidade_inexistente SMALLINT,
    qt_salas_utilizadas_dentro INTEGER,
    qt_salas_utilizadas_fora INTEGER,
    qt_salas_utilizadas INTEGER,
    qt_salas_utiliza_climatizadas INTEGER,
    qt_salas_utilizadas_acessiveis INTEGER,
    in_computador SMALLINT,
    in_equip_copiadora SMALLINT,
    in_equip_impressora SMALLINT,
    in_equip_impressora_mult SMALLINT,
    in_equip_dvd SMALLINT,
    in_equip_som SMALLINT,
    in_equip_lousa_digital SMALLINT,
    qt_equip_lousa_digital INTEGER,
    in_equip_multimidia SMALLINT,
    in_desktop_aluno SMALLINT,
    qt_desktop_aluno INTEGER,
    in_comp_portatil_aluno SMALLINT,
    qt_comp_portatil_aluno INTEGER,
    in_tablet_aluno SMALLINT,
    qt_tablet_aluno INTEGER,
    in_internet SMALLINT,
    in_internet_alunos SMALLINT,
    in_internet_administrativo SMALLINT,
    in_internet_aprendizagem SMALLINT,
    in_internet_comunidade SMALLINT,
    in_aces_internet_disp_pessoais SMALLINT,
    in_banda_larga SMALLINT,
    in_prof_administrativos SMALLINT,
    qt_prof_administrativos INTEGER,
    in_prof_servicos_gerais SMALLINT,
    qt_prof_servicos_gerais INTEGER,
    in_prof_nutricionista SMALLINT,
    qt_prof_nutricionista INTEGER,
    in_prof_psicologo SMALLINT,
    qt_prof_psicologo INTEGER,
    in_prof_pedagogia SMALLINT,
    qt_prof_pedagogia INTEGER,
    in_prof_seguranca SMALLINT,
    qt_prof_seguranca INTEGER,
    in_prof_monitores SMALLINT,
    qt_prof_monitores INTEGER,
    in_prof_trad_libras SMALLINT,
    qt_prof_trad_libras INTEGER,
    in_alimentacao SMALLINT,
    in_material_ped_indigena SMALLINT,
    in_material_ped_etnico SMALLINT,
    in_material_ped_campo SMALLINT,
    in_material_ped_bil_surdos SMALLINT,
    in_material_ped_agricola SMALLINT,
    in_material_ped_quilombola SMALLINT,
    in_material_ped_edu_esp SMALLINT,
    in_educacao_indigena SMALLINT,
    tp_indigena_lingua SMALLINT, -- Língua em que o ensino é ministrado (1 - Somente em Língua Indígena, 2 - Somente em Língua Portuguesa, 3 - Em Língua Indígena e em Língua Portuguesa)
    in_reserva_ppi SMALLINT,
    in_reserva_renda SMALLINT,
    in_reserva_publica SMALLINT,
    in_reserva_pcd SMALLINT,
    in_reserva_outros SMALLINT,
    in_reserva_nenhuma SMALLINT,
    in_redes_sociais SMALLINT,
    in_espaco_atividade SMALLINT,
    in_espaco_equipamento SMALLINT,
    in_orgao_ass_pais SMALLINT,
    in_orgao_ass_pais_mestres SMALLINT,
    in_orgao_conselho_escolar SMALLINT,
    in_orgao_gremio_estudantil SMALLINT,
    in_educ_amb_curricular SMALLINT,
    in_educ_amb_projetos SMALLINT,
    in_educ_amb_nenhuma SMALLINT,
    tp_aee SMALLINT, -- Tipo de atendimento educacional especializado (AEE) (0 - Não oferece, 1 - Não exclusivo, 2 - Exclusivo)
    tp_atividade_complementar SMALLINT, -- Tipo de atividade complementar (0 - Não oferece, 1 - Não exclusivo, 2 - Exclusivo)
    in_regular SMALLINT,
    in_diurno SMALLINT,
    in_noturno SMALLINT,
    in_ead SMALLINT,
    in_escolarizacao SMALLINT,
    in_inf SMALLINT,
    in_inf_cre SMALLINT,
    in_inf_pre SMALLINT,
    in_fund SMALLINT,
    in_fund_ai SMALLINT,
    in_fund_af SMALLINT,
    in_med SMALLINT,
    in_prof SMALLINT,
    in_prof_tec SMALLINT,
    in_eja SMALLINT,
    in_eja_fund SMALLINT,
    in_eja_med SMALLINT,
    in_esp SMALLINT,
    qt_mat_bas INTEGER, -- Matrículas na Ed. Básica
    qt_mat_inf INTEGER, -- Matrículas na Ed. Infantil
    qt_mat_inf_cre INTEGER, -- Matrículas em Creche
    qt_mat_inf_pre INTEGER, -- Matrículas em Pré-escola
    qt_mat_fund INTEGER, -- Matrículas no Ens. Fund.
    qt_mat_fund_ai INTEGER, -- Matrículas Ens. Fund. Anos Iniciais
    qt_mat_fund_ai_1 INTEGER, -- Matrículas Ens. Fund. 1º Ano
    qt_mat_fund_ai_2 INTEGER, -- Matrículas Ens. Fund. 2º Ano
    qt_mat_fund_ai_3 INTEGER, -- Matrículas Ens. Fund. 3º Ano
    qt_mat_fund_ai_4 INTEGER, -- Matrículas Ens. Fund. 4º Ano
    qt_mat_fund_ai_5 INTEGER, -- Matrículas Ens. Fund. 5º Ano
    qt_mat_fund_af INTEGER, -- Matrículas Ens. Fund. Anos Finais
    qt_mat_fund_af_6 INTEGER, -- Matrículas Ens. Fund. 6º Ano
    qt_mat_fund_af_7 INTEGER, -- Matrículas Ens. Fund. 7º Ano
    qt_mat_fund_af_8 INTEGER, -- Matrículas Ens. Fund. 8º Ano
    qt_mat_fund_af_9 INTEGER, -- Matrículas Ens. Fund. 9º Ano
    qt_mat_med INTEGER, -- Matrículas no Ens. Médio
    qt_mat_med_prop_ns INTEGER, -- Matrículas Ens. Médio Propedêutico (Não Seriado)
    qt_mat_med_ct INTEGER, -- Matrículas Ens. Médio Téc.
    qt_mat_med_ct_1 INTEGER, -- Matrículas Ens. Médio Téc. 1ª Série
    qt_mat_med_ct_2 INTEGER, -- Matrículas Ens. Médio Téc. 2ª Série
    qt_mat_med_ct_3 INTEGER, -- Matrículas Ens. Médio Téc. 3ª Série
    qt_mat_med_ct_4 INTEGER, -- Matrículas Ens. Médio Téc. 4ª Série
    qt_mat_med_ct_ns INTEGER, -- Matrículas Ens. Médio Téc. (Não Seriado)
    qt_mat_med_nm INTEGER, -- Matrículas Ens. Médio Normal/Magistério
    qt_mat_med_nm_1 INTEGER, -- Matrículas Ens. Médio Normal/Magistério 1ª Série
    qt_mat_med_nm_2 INTEGER, -- Matrículas Ens. Médio Normal/Magistério 2ª Série
    qt_mat_med_nm_3 INTEGER, -- Matrículas Ens. Médio Normal/Magistério 3ª Série
    qt_mat_med_nm_4 INTEGER, -- Matrículas Ens. Médio Normal/Magistério 4ª Série
    qt_mat_prof INTEGER, -- Matrículas Ed. Prof.
    qt_mat_prof_tec INTEGER, -- Matrículas Ed. Prof. Téc.
    qt_mat_eja INTEGER, -- Matrículas EJA
    qt_mat_eja_fund INTEGER, -- Matrículas EJA Ens. Fund.
    qt_mat_eja_med INTEGER, -- Matrículas EJA Ens. Médio
    qt_mat_esp INTEGER, -- Matrículas Ed. Especial
    qt_mat_bas_fem INTEGER, -- Matrículas Femininas
    qt_mat_bas_masc INTEGER, -- Matrículas Masculinas
    qt_mat_bas_branca INTEGER, -- Matrículas Cor Branca
    qt_mat_bas_preta INTEGER, -- Matrículas Cor Preta
    qt_mat_bas_parda INTEGER, -- Matrículas Cor Parda
    qt_mat_bas_amarela INTEGER, -- Matrículas Cor Amarela
    qt_mat_bas_indigena INTEGER, -- Matrículas Indígena
    qt_mat_bas_d INTEGER, -- Matrículas Diurno
    qt_mat_bas_n INTEGER, -- Matrículas Noturno
    qt_mat_bas_ead INTEGER, -- Matrículas EAD
    qt_mat_inf_int INTEGER, -- Matrículas Ed. Infantil Integral
    qt_mat_inf_cre_int INTEGER, -- Matrículas Creche Integral
    qt_mat_inf_pre_int INTEGER, -- Matrículas Pré-escola Integral
    qt_mat_fund_int INTEGER, -- Matrículas Ens. Fund. Integral
    qt_mat_med_int INTEGER, -- Matrículas Ens. Médio Integral
    qt_mat_zr_urb INTEGER, -- Matrículas Zona Urbana
    qt_mat_zr_rur INTEGER, -- Matrículas Zona Rural
    qt_mat_zr_na INTEGER, -- Matrículas Zona Não Diferenciada
    qt_transp_publico INTEGER, -- Matrículas com Transp. Público
    qt_transp_resp_est INTEGER, -- Matrículas Transp. Resp. Estado
    qt_transp_resp_mun INTEGER, -- Matrículas Transp. Resp. Município
    qt_doc_bas INTEGER, -- Docentes na Ed. Básica
    qt_doc_inf INTEGER, -- Docentes na Ed. Infantil
    qt_doc_inf_cre INTEGER, -- Docentes em Creche
    qt_doc_inf_pre INTEGER, -- Docentes em Pré-escola
    qt_doc_fund INTEGER, -- Docentes no Ens. Fund.
    qt_doc_med INTEGER, -- Docentes no Ens. Médio
    qt_doc_prof INTEGER, -- Docentes na Ed. Prof.
    qt_doc_prof_tec INTEGER, -- Docentes na Ed. Prof. Téc.
    qt_doc_eja INTEGER, -- Docentes na EJA
    qt_doc_eja_fund INTEGER, -- Docentes na EJA Ens. Fund.
    qt_doc_eja_med INTEGER, -- Docentes na EJA Ens. Médio
    qt_doc_esp INTEGER, -- Docentes na Ed. Especial
    qt_tur_bas INTEGER, -- Turmas na Ed. Básica
    qt_tur_inf INTEGER, -- Turmas na Ed. Infantil
    qt_tur_inf_cre INTEGER, -- Turmas em Creche
    qt_tur_inf_pre INTEGER, -- Turmas em Pré-escola
    qt_tur_fund INTEGER, -- Turmas no Ens. Fund.
    qt_tur_fund_ai INTEGER, -- Turmas Ens. Fund. Anos Iniciais
    qt_tur_fund_af INTEGER, -- Turmas Ens. Fund. Anos Finais
    qt_tur_med INTEGER, -- Turmas no Ens. Médio
    qt_tur_prof INTEGER, -- Turmas na Ed. Prof.
    qt_tur_prof_tec INTEGER, -- Turmas na Ed. Prof. Téc.
    qt_tur_eja INTEGER, -- Turmas EJA
    qt_tur_eja_fund INTEGER, -- Turmas EJA Ens. Fund.
    qt_tur_eja_med INTEGER, -- Turmas EJA Ens. Médio
    qt_tur_esp INTEGER, -- Turmas Ed. Especial
    qt_tur_bas_d INTEGER, -- Turmas Diurno
    qt_tur_bas_n INTEGER, -- Turmas Noturno
    qt_tur_bas_ead INTEGER, -- Turmas EAD
    qt_tur_inf_int INTEGER, -- Turmas Ed. Infantil Integral
    qt_tur_inf_cre_int INTEGER, -- Turmas Creche Integral
    qt_tur_inf_pre_int INTEGER, -- Turmas Pré-escola Integral
    qt_tur_fund_int INTEGER, -- Turmas Ens. Fund. Integral
    qt_tur_fund_ai_int INTEGER, -- Turmas Ens. Fund. AI Integral
    qt_tur_fund_af_int INTEGER, -- Turmas Ens. Fund. AF Integral
    qt_tur_med_int INTEGER -- Turmas Ens. Médio Integral
);

-- Tabela para Municípios
CREATE TABLE public.municipio (
    cd_mun INTEGER, -- Código do Município
    nm_mun TEXT,
    cd_rgi INTEGER, -- Código da região imediata
    cd_rgint INTEGER, -- Código da região intermediária
    cd_uf INTEGER, -- Código da UF (Estado)
    cd_regia INTEGER, -- Código da Região
    cd_concu INTEGER,
    area_km2 NUMERIC,
    geometry public.geometry
);

-- Tabela para País
CREATE TABLE public.pais (
    pais TEXT,
    area_km2 NUMERIC,
    geometry public.geometry
);

-- Tabela para Regiões
CREATE TABLE public.regiao (
    cd_regia INTEGER, -- Código da Região
    nm_regia TEXT,
    sigla_rg TEXT,
    area_km2 NUMERIC,
    geometry public.geometry
);

-- Tabela para Regiões Geográficas Imediatas
CREATE TABLE public.rg_imediata (
    cd_rgi INTEGER, -- Código da região imediata
    nm_rgi TEXT,
    cd_rgint INTEGER, -- Código da região intermediária
    cd_uf INTEGER, -- Código da UF (Estado)
    cd_regia INTEGER, -- Código da Região
    area_km2 NUMERIC,
    geometry public.geometry
);

-- Tabela para Regiões Geográficas Intermediárias
CREATE TABLE public.rg_intermediaria (
    cd_rgint INTEGER, -- Código da região intermediária
    nm_rgint TEXT,
    cd_uf INTEGER, -- Código da UF (Estado)
    cd_regia INTEGER, -- Código da Região
    area_km2 NUMERIC,
    geometry public.geometry
);

-- Tabela para Setores Censitários
CREATE TABLE public.setor (
    cd_setor TEXT,
    situacao TEXT,
    cd_sit INTEGER,
    cd_tipo INTEGER,
    area_km2 NUMERIC,
    cd_regia INTEGER, -- Código da Região
    cd_uf INTEGER, -- Código da UF (Estado)
    cd_mun INTEGER, -- Código do Município
    cd_dist INTEGER,
    cd_subdist INTEGER,
    cd_bairro INTEGER,
    nm_bairro TEXT,
    cd_nu INTEGER,
    nm_nu TEXT,
    cd_fcu INTEGER,
    nm_fcu TEXT,
    cd_aglom INTEGER,
    nm_aglom TEXT,
    cd_rgint INTEGER, -- Código da região intermediária
    cd_rgi INTEGER, -- Código da região imediata
    geometry public.geometry
);

-- Tabela padrão do PostGIS para referências espaciais
CREATE TABLE public.spatial_ref_sys (
    srid INTEGER NOT NULL PRIMARY KEY,
    auth_name VARCHAR(256),
    auth_srid INTEGER,
    srtext VARCHAR(2048),
    proj4text VARCHAR(2048)
);

-- Tabela para Subdistritos
CREATE TABLE public.subdistrito (
    cd_regia INTEGER, -- Código da Região
    cd_uf INTEGER, -- Código da UF (Estado)
    cd_mun INTEGER, -- Código do Município
    cd_dist INTEGER,
    cd_subdist INTEGER,
    nm_subdist TEXT,
    cd_rgint INTEGER, -- Código da região intermediária
    cd_rgi INTEGER, -- Código da região imediata
    geometry public.geometry
);

-- Tabela para Unidades Federativas (Estados)
CREATE TABLE public.unidade_federativa (
    cd_uf INTEGER, -- Código da UF (Estado)
    nm_uf TEXT,
    sigla_uf TEXT,
    cd_regia INTEGER, -- Código da Região
    area_km2 NUMERIC, -- Área em kilometros quadrados
    geometry public.geometry
);