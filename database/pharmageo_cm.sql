-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1
-- Generation Time: Apr 10, 2026 at 11:28 AM
-- Server version: 10.4.32-MariaDB
-- PHP Version: 8.2.12

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Database: `pharmageo_cm`
--

-- --------------------------------------------------------

--
-- Table structure for table `audit_logs`
--

CREATE TABLE `audit_logs` (
  `id` int(11) NOT NULL,
  `user_id` int(11) DEFAULT NULL,
  `user_email` varchar(255) DEFAULT NULL,
  `user_role` varchar(50) DEFAULT NULL,
  `action` varchar(100) NOT NULL,
  `table_name` varchar(100) DEFAULT NULL,
  `record_id` int(11) DEFAULT NULL,
  `old_value` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL CHECK (json_valid(`old_value`)),
  `new_value` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL CHECK (json_valid(`new_value`)),
  `description` text DEFAULT NULL,
  `ip_address` varchar(45) DEFAULT NULL,
  `user_agent` varchar(500) DEFAULT NULL,
  `session_id` varchar(255) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Journal d audit immuable';

--
-- Dumping data for table `audit_logs`
--

INSERT INTO `audit_logs` (`id`, `user_id`, `user_email`, `user_role`, `action`, `table_name`, `record_id`, `old_value`, `new_value`, `description`, `ip_address`, `user_agent`, `session_id`, `created_at`) VALUES
(1, 1, 'superadmin@pharmageo.cm', 'super_admin', 'CREATE', 'users', 2, NULL, '{\"email\":\"admin@pharmageo.cm\",\"role\":\"admin\"}', 'Création du compte administrateur Marie Ngono', '192.168.1.1', 'Mozilla/5.0 (Windows NT 10.0)', NULL, '2026-01-05 09:05:00'),
(2, 2, 'admin@pharmageo.cm', 'admin', 'VERIFY_PHARMACY', 'pharmacies', 1, '{\"verification_status\":\"pending\"}', '{\"verification_status\":\"verified\",\"verified_by\":2}', 'Vérification de la Pharmacie du Centre — Yaoundé', '192.168.1.2', 'Mozilla/5.0 (Macintosh; Intel Mac OS X)', NULL, '2026-01-15 10:00:00'),
(3, 2, 'admin@pharmageo.cm', 'admin', 'BLACKLIST', 'users', 5, '{\"is_blacklisted\":false}', '{\"is_blacklisted\":true,\"blacklist_reason\":\"Utilisation frauduleuse détectée\"}', 'Mise en liste noire du patient Jean Fotso — fraude détectée', '192.168.1.2', 'Mozilla/5.0 (Macintosh; Intel Mac OS X)', NULL, '2026-02-20 14:30:00'),
(4, 3, 'pharm.yaounde@pharmageo.cm', 'pharmacien', 'STOCK_UPDATE', 'pharmacy_stocks', 1, '{\"quantity\":450,\"price_fcfa\":320}', '{\"quantity\":500,\"price_fcfa\":350}', 'Mise à jour stock Paracétamol 500mg — Pharmacie du Centre', '196.28.10.5', 'PharmaGeo Mobile App/1.0 Android', NULL, '2026-03-10 08:15:00'),
(5, NULL, NULL, NULL, 'CREATE', 'medications', 30, NULL, '{\"name\":\"Tramadol 50mg\",\"controlled_substance\":true}', 'Ajout médicament contrôlé Tramadol 50mg par le système', NULL, 'System/Scheduler', NULL, '2026-03-15 03:00:00'),
(6, 2, 'admin@pharmageo.cm', 'admin', 'LOGIN', 'users', 2, 'null', 'null', 'Connexion réussie de admin@pharmageo.cm depuis 127.0.0.1', '127.0.0.1', 'python-requests/2.32.2', NULL, '2026-04-10 07:50:38'),
(7, 2, 'admin@pharmageo.cm', 'admin', 'LOGIN', 'users', 2, 'null', 'null', 'Connexion réussie de admin@pharmageo.cm depuis 127.0.0.1', '127.0.0.1', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36 Edg/146.0.0.0', NULL, '2026-04-10 08:01:03'),
(8, 2, 'admin@pharmageo.cm', 'admin', 'LOGIN', 'users', 2, 'null', 'null', 'Connexion réussie de admin@pharmageo.cm depuis 127.0.0.1', '127.0.0.1', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36 Edg/146.0.0.0', NULL, '2026-04-10 08:02:49'),
(9, 1, 'superadmin@pharmageo.cm', 'super_admin', 'LOGIN', 'users', 1, 'null', 'null', 'Connexion réussie de superadmin@pharmageo.cm depuis 127.0.0.1', '127.0.0.1', 'python-requests/2.32.2', NULL, '2026-04-10 08:08:23'),
(10, 2, 'admin@pharmageo.cm', 'admin', 'LOGIN', 'users', 2, 'null', 'null', 'Connexion réussie de admin@pharmageo.cm depuis 127.0.0.1', '127.0.0.1', 'python-requests/2.32.2', NULL, '2026-04-10 08:08:27'),
(11, 3, 'pharm.yaounde@pharmageo.cm', 'pharmacien', 'LOGIN', 'users', 3, 'null', 'null', 'Connexion réussie de pharm.yaounde@pharmageo.cm depuis 127.0.0.1', '127.0.0.1', 'python-requests/2.32.2', NULL, '2026-04-10 08:08:27'),
(12, 4, 'pharm.douala@pharmageo.cm', 'pharmacien', 'LOGIN', 'users', 4, 'null', 'null', 'Connexion réussie de pharm.douala@pharmageo.cm depuis 127.0.0.1', '127.0.0.1', 'python-requests/2.32.2', NULL, '2026-04-10 08:08:28'),
(13, 5, 'patient1@gmail.com', 'patient', 'LOGIN', 'users', 5, 'null', 'null', 'Connexion réussie de patient1@gmail.com depuis 127.0.0.1', '127.0.0.1', 'python-requests/2.32.2', NULL, '2026-04-10 08:08:28'),
(14, 2, 'admin@pharmageo.cm', 'admin', 'LOGIN', 'users', 2, 'null', 'null', 'Connexion réussie de admin@pharmageo.cm depuis 127.0.0.1', '127.0.0.1', 'Mozilla/5.0 (Windows NT; Windows NT 10.0; en-US) WindowsPowerShell/5.1.26100.7920', NULL, '2026-04-10 08:16:06'),
(15, 2, 'admin@pharmageo.cm', 'admin', 'LOGIN', 'users', 2, 'null', 'null', 'Connexion réussie de admin@pharmageo.cm depuis 127.0.0.1', '127.0.0.1', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36 Edg/146.0.0.0', NULL, '2026-04-10 08:18:15'),
(16, 2, 'admin@pharmageo.cm', 'admin', 'LOGIN', 'users', 2, 'null', 'null', 'Connexion réussie de admin@pharmageo.cm depuis 127.0.0.1', '127.0.0.1', 'Mozilla/5.0 (Windows NT; Windows NT 10.0; en-US) WindowsPowerShell/5.1.26100.7920', NULL, '2026-04-10 08:27:03'),
(17, 2, 'admin@pharmageo.cm', 'admin', 'LOGIN', 'users', 2, 'null', 'null', 'Connexion réussie de admin@pharmageo.cm depuis 127.0.0.1', '127.0.0.1', 'python-requests/2.32.2', NULL, '2026-04-10 08:31:19'),
(18, 2, 'admin@pharmageo.cm', 'admin', 'LOGIN', 'users', 2, 'null', 'null', 'Connexion réussie de admin@pharmageo.cm depuis 127.0.0.1', '127.0.0.1', 'python-requests/2.32.2', NULL, '2026-04-10 08:50:05'),
(19, 2, 'admin@pharmageo.cm', 'admin', 'LOGOUT', 'users', 2, 'null', 'null', 'Déconnexion de admin@pharmageo.cm', '127.0.0.1', 'python-requests/2.32.2', NULL, '2026-04-10 08:50:09'),
(20, NULL, NULL, NULL, 'CREATE', 'users', 15, 'null', '{\"email\": \"testuser1775811009@gmail.com\", \"role\": \"patient\"}', 'Inscription publique de testuser1775811009@gmail.com depuis 127.0.0.1', '127.0.0.1', 'python-requests/2.32.2', NULL, '2026-04-10 08:50:12');

-- --------------------------------------------------------

--
-- Table structure for table `connection_logs`
--

CREATE TABLE `connection_logs` (
  `id` int(11) NOT NULL,
  `user_id` int(11) DEFAULT NULL,
  `user_email` varchar(255) DEFAULT NULL COMMENT 'Dénormalisé',
  `event_type` enum('login_success','login_failed','logout','token_refresh','password_reset_request','password_reset_success','account_locked','account_unlocked') NOT NULL,
  `ip_address` varchar(45) NOT NULL,
  `user_agent` varchar(500) DEFAULT NULL,
  `device_type` varchar(50) DEFAULT NULL COMMENT 'mobile, desktop, tablet',
  `location_city` varchar(100) DEFAULT NULL COMMENT 'Yaoundé, Douala... (si dispo)',
  `failure_reason` varchar(255) DEFAULT NULL COMMENT 'Motif d échec si login_failed',
  `created_at` datetime NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Journal dédié aux événements de connexion';

--
-- Dumping data for table `connection_logs`
--

INSERT INTO `connection_logs` (`id`, `user_id`, `user_email`, `event_type`, `ip_address`, `user_agent`, `device_type`, `location_city`, `failure_reason`, `created_at`) VALUES
(1, 1, 'superadmin@pharmageo.cm', 'login_success', '192.168.1.1', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0', 'desktop', 'Yaoundé', NULL, '2026-04-01 07:45:00'),
(2, NULL, 'hacker@evil.com', 'login_failed', '41.223.15.100', 'curl/7.88.1', 'desktop', NULL, 'email_not_found', '2026-04-01 09:00:00'),
(3, 5, 'patient1@gmail.com', 'login_failed', '196.28.50.200', 'Mozilla/5.0 (Linux; Android 13) Mobile Safari/537.36', 'mobile', 'Douala', 'wrong_password', '2026-04-02 11:20:00'),
(4, 3, 'pharm.yaounde@pharmageo.cm', 'login_success', '196.28.10.5', 'PharmaGeo Mobile App/1.0 (Android 12; Samsung Galaxy A53)', 'mobile', 'Yaoundé', NULL, '2026-04-03 08:05:00'),
(5, 5, 'patient1@gmail.com', 'account_locked', '196.28.50.200', 'Mozilla/5.0 (Linux; Android 13) Mobile Safari/537.36', 'mobile', 'Douala', 'Compte verrouillé après 5 tentatives consécutives échouées', '2026-04-02 11:25:00'),
(6, 1, 'superadmin@pharmageo.cm', 'login_success', '192.168.1.1', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0', 'desktop', 'Yaoundé', NULL, '2026-04-01 07:45:00'),
(7, NULL, 'hacker@evil.com', 'login_failed', '41.223.15.100', 'curl/7.88.1', 'desktop', NULL, 'email_not_found', '2026-04-01 09:00:00'),
(8, 5, 'patient1@gmail.com', 'login_failed', '196.28.50.200', 'Mozilla/5.0 (Linux; Android 13) Mobile Safari/537.36', 'mobile', 'Douala', 'wrong_password', '2026-04-02 11:20:00'),
(9, 3, 'pharm.yaounde@pharmageo.cm', 'login_success', '196.28.10.5', 'PharmaGeo Mobile App/1.0 (Android 12; Samsung Galaxy A53)', 'mobile', 'Yaoundé', NULL, '2026-04-03 08:05:00'),
(10, 5, 'patient1@gmail.com', 'account_locked', '196.28.50.200', 'Mozilla/5.0 (Linux; Android 13) Mobile Safari/537.36', 'mobile', 'Douala', 'Compte verrouillé après 5 tentatives consécutives échouées', '2026-04-02 11:25:00'),
(11, 2, 'admin@pharmageo.cm', 'login_failed', '127.0.0.1', 'python-requests/2.32.2', NULL, NULL, 'wrong_password', '2026-04-10 07:48:50'),
(12, 2, 'admin@pharmageo.cm', 'login_success', '127.0.0.1', 'python-requests/2.32.2', NULL, NULL, NULL, '2026-04-10 07:50:38'),
(13, 2, 'admin@pharmageo.cm', 'login_success', '127.0.0.1', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36 Edg/146.0.0.0', NULL, NULL, NULL, '2026-04-10 08:01:03'),
(14, 2, 'admin@pharmageo.cm', 'login_failed', '127.0.0.1', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36 Edg/146.0.0.0', NULL, NULL, 'wrong_password', '2026-04-10 08:01:38'),
(15, 2, 'admin@pharmageo.cm', 'login_success', '127.0.0.1', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36 Edg/146.0.0.0', NULL, NULL, NULL, '2026-04-10 08:02:49'),
(16, 1, 'superadmin@pharmageo.cm', 'login_success', '127.0.0.1', 'python-requests/2.32.2', NULL, NULL, NULL, '2026-04-10 08:08:23'),
(17, 2, 'admin@pharmageo.cm', 'login_success', '127.0.0.1', 'python-requests/2.32.2', NULL, NULL, NULL, '2026-04-10 08:08:27'),
(18, 3, 'pharm.yaounde@pharmageo.cm', 'login_success', '127.0.0.1', 'python-requests/2.32.2', NULL, NULL, NULL, '2026-04-10 08:08:27'),
(19, 4, 'pharm.douala@pharmageo.cm', 'login_success', '127.0.0.1', 'python-requests/2.32.2', NULL, NULL, NULL, '2026-04-10 08:08:28'),
(20, 5, 'patient1@gmail.com', 'login_success', '127.0.0.1', 'python-requests/2.32.2', NULL, NULL, NULL, '2026-04-10 08:08:28'),
(21, 2, 'admin@pharmageo.cm', 'login_success', '127.0.0.1', 'Mozilla/5.0 (Windows NT; Windows NT 10.0; en-US) WindowsPowerShell/5.1.26100.7920', NULL, NULL, NULL, '2026-04-10 08:16:06'),
(22, 2, 'admin@pharmageo.cm', 'login_success', '127.0.0.1', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36 Edg/146.0.0.0', NULL, NULL, NULL, '2026-04-10 08:18:15'),
(23, 2, 'admin@pharmageo.cm', 'login_success', '127.0.0.1', 'Mozilla/5.0 (Windows NT; Windows NT 10.0; en-US) WindowsPowerShell/5.1.26100.7920', NULL, NULL, NULL, '2026-04-10 08:27:03'),
(24, 2, 'admin@pharmageo.cm', 'login_success', '127.0.0.1', 'python-requests/2.32.2', NULL, NULL, NULL, '2026-04-10 08:31:19'),
(25, 2, 'admin@pharmageo.cm', 'login_success', '127.0.0.1', 'python-requests/2.32.2', NULL, NULL, NULL, '2026-04-10 08:50:05'),
(26, 2, 'admin@pharmageo.cm', 'token_refresh', '127.0.0.1', 'python-requests/2.32.2', NULL, NULL, NULL, '2026-04-10 08:50:07'),
(27, 2, 'admin@pharmageo.cm', 'logout', '127.0.0.1', 'python-requests/2.32.2', NULL, NULL, NULL, '2026-04-10 08:50:09'),
(28, 2, 'admin@pharmageo.cm', 'password_reset_request', '127.0.0.1', NULL, NULL, NULL, NULL, '2026-04-10 08:50:14');

-- --------------------------------------------------------

--
-- Table structure for table `data_error_reports`
--

CREATE TABLE `data_error_reports` (
  `id` int(11) NOT NULL,
  `reporter_user_id` int(11) DEFAULT NULL,
  `pharmacy_id` int(11) NOT NULL,
  `medication_id` int(11) DEFAULT NULL,
  `error_type` enum('wrong_stock','wrong_price','pharmacy_closed','wrong_location','counterfeit_suspicion','other') NOT NULL,
  `description` text DEFAULT NULL,
  `status` enum('pending','reviewed','resolved') NOT NULL DEFAULT 'pending',
  `auto_flagged` tinyint(1) NOT NULL DEFAULT 0 COMMENT 'Flaggé automatiquement si ≥3 reports',
  `created_at` datetime NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Signalements d erreurs de données par les patients';

-- --------------------------------------------------------

--
-- Table structure for table `medications`
--

CREATE TABLE `medications` (
  `id` int(11) NOT NULL,
  `name` varchar(255) NOT NULL COMMENT 'Nom commercial principal',
  `dci` varchar(255) DEFAULT NULL COMMENT 'Dénomination commune internationale',
  `aliases` text DEFAULT NULL COMMENT 'JSON array ["Doliprane","Para"]',
  `category` varchar(100) DEFAULT NULL COMMENT 'antibiotique, antipaludéen, etc.',
  `description` text DEFAULT NULL,
  `requires_prescription` tinyint(1) NOT NULL DEFAULT 0,
  `controlled_substance` tinyint(1) NOT NULL DEFAULT 0 COMMENT 'Stupéfiants → non affiché publiquement',
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `deleted_at` datetime DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Catalogue médicaments PharmaGeo CM';

--
-- Dumping data for table `medications`
--

INSERT INTO `medications` (`id`, `name`, `dci`, `aliases`, `category`, `description`, `requires_prescription`, `controlled_substance`, `created_at`, `deleted_at`) VALUES
(1, 'Paracétamol 500mg', 'Paracétamol', '[\"Doliprane\",\"Para\",\"Paracet\",\"Efferalgan\",\"Paramol\"]', 'Analgésique/Antipyrétique', 'Traitement de la douleur légère à modérée et de la fièvre.', 0, 0, '2026-04-10 07:27:35', NULL),
(2, 'Artémether/Luméfantrine', 'Artémether + Luméfantrine', '[\"Coartem\",\"Lumartem\",\"AL\",\"Artefan\"]', 'Antipaludéen', 'Traitement de première ligne du paludisme non compliqué à P. falciparum.', 1, 0, '2026-04-10 07:27:35', NULL),
(3, 'Amoxicilline 500mg', 'Amoxicilline', '[\"Clamoxyl\",\"Amox\",\"Amoxil\",\"Flemoxin\"]', 'Antibiotique (pénicilline)', 'Infections bactériennes courantes : ORL, respiratoires, urinaires.', 1, 0, '2026-04-10 07:27:35', NULL),
(4, 'Métronidazole 500mg', 'Métronidazole', '[\"Flagyl\",\"Metro\",\"Metrozol\"]', 'Antibiotique/Antiparasitaire', 'Infections anaérobies, amibiase, trichomonase, giardiase.', 1, 0, '2026-04-10 07:27:35', NULL),
(5, 'Quinine 500mg', 'Quinine sulfate', '[\"Quinimax\",\"Surquina\",\"Quinisulfate\"]', 'Antipaludéen', 'Traitement du paludisme grave et des cas résistants.', 1, 0, '2026-04-10 07:27:35', NULL),
(6, 'Ibuprofène 400mg', 'Ibuprofène', '[\"Advil\",\"Brufen\",\"Nurofen\",\"Ibu\"]', 'AINS', 'Anti-inflammatoire, analgésique et antipyrétique.', 0, 0, '2026-04-10 07:27:35', NULL),
(7, 'Oméprazole 20mg', 'Oméprazole', '[\"Mopral\",\"Losec\",\"Omeran\",\"Ulcozol\"]', 'Inhibiteur de la pompe à protons', 'Ulcères gastriques, reflux gastro-œsophagien, syndrome de Zollinger-Ellison.', 0, 0, '2026-04-10 07:27:35', NULL),
(8, 'Amlodipine 5mg', 'Amlodipine', '[\"Amlor\",\"Norvasc\",\"Amlopin\"]', 'Antihypertenseur (inhibiteur calcique)', 'Hypertension artérielle, angor stable.', 1, 0, '2026-04-10 07:27:35', NULL),
(9, 'Metformine 500mg', 'Metformine', '[\"Glucophage\",\"Metforal\",\"Stagid\"]', 'Antidiabétique oral (biguanide)', 'Diabète de type 2, en particulier chez le patient en surpoids.', 1, 0, '2026-04-10 07:27:35', NULL),
(10, 'Insuline Humaine NPH', 'Insuline isophane humaine', '[\"Insulatard\",\"Humulin N\",\"Insuman Basal\"]', 'Antidiabétique injectable', 'Diabète de type 1 et diabète de type 2 nécessitant une insulinothérapie.', 1, 0, '2026-04-10 07:27:35', NULL),
(11, 'Cotrimoxazole 480mg', 'Sulfaméthoxazole + Triméthoprime', '[\"Bactrim\",\"Septrin\",\"Cotrim\",\"SMX/TMP\"]', 'Antibiotique (sulfamide)', 'Infections urinaires, pneumocystose, prophylaxie VIH.', 1, 0, '2026-04-10 07:27:35', NULL),
(12, 'Doxycycline 100mg', 'Doxycycline', '[\"Vibramycine\",\"Doxycyclin\",\"Doxylin\"]', 'Antibiotique (tétracycline)', 'Infections à chlamydia, rickettsioses, prophylaxie antipaludéenne.', 1, 0, '2026-04-10 07:27:35', NULL),
(13, 'Ciprofloxacine 500mg', 'Ciprofloxacine', '[\"Ciflox\",\"Ciprobay\",\"Cipro\",\"Cifran\"]', 'Antibiotique (fluoroquinolone)', 'Infections urinaires, digestives, respiratoires, gonorrhée.', 1, 0, '2026-04-10 07:27:35', NULL),
(14, 'Diclofénac 50mg', 'Diclofénac sodique', '[\"Voltarène\",\"Dicloflex\",\"Cataflam\",\"Voltaren\"]', 'AINS', 'Douleurs musculo-squelettiques, dysménorrhée, inflammation post-traumatique.', 0, 0, '2026-04-10 07:27:35', NULL),
(15, 'Prednisolone 5mg', 'Prednisolone', '[\"Solupred\",\"Hydrocortancyl\",\"Prednis\"]', 'Corticoïde', 'Maladies inflammatoires, allergies sévères, insuffisance surrénale.', 1, 0, '2026-04-10 07:27:35', NULL),
(16, 'Salbutamol spray 100mcg', 'Salbutamol', '[\"Ventoline\",\"Ventolin\",\"Salbulin\",\"Airomir\"]', 'Bronchodilatateur (béta-2 agoniste)', 'Bronchospasme, asthme, BPCO.', 1, 0, '2026-04-10 07:27:35', NULL),
(17, 'Loratadine 10mg', 'Loratadine', '[\"Clarityne\",\"Claritin\",\"Loratyne\",\"Loridin\"]', 'Antihistaminique H1', 'Rhinite allergique, urticaire, conjonctivite allergique.', 0, 0, '2026-04-10 07:27:35', NULL),
(18, 'Zinc + Vitamine C', 'Zinc sulfate + Acide ascorbique', '[\"Zinc-C\",\"Zincovit\",\"ZincPlus\"]', 'Supplément nutritionnel', 'Complémentation en zinc et vitamine C, soutien immunitaire.', 0, 0, '2026-04-10 07:27:35', NULL),
(19, 'Acide folique 5mg', 'Acide folique', '[\"Folacine\",\"Folic\",\"Spéciafoldine\"]', 'Vitamine B9', 'Anémie mégaloblastique, supplémentation en grossesse.', 0, 0, '2026-04-10 07:27:35', NULL),
(20, 'Fer ferreux 65mg', 'Sulfate ferreux', '[\"Tardyferon\",\"Fumafer\",\"Fer Sandoz\",\"Fero-Grad\"]', 'Supplément en fer', 'Anémie ferriprive, supplémentation pendant la grossesse.', 0, 0, '2026-04-10 07:27:35', NULL),
(21, 'Mébendazole 500mg', 'Mébendazole', '[\"Vermox\",\"Pripsen\",\"Mebenix\"]', 'Anthelminthique', 'Oxyurose, ascaridiase, ankylostomiase, trichocéphalose.', 0, 0, '2026-04-10 07:27:35', NULL),
(22, 'Érythromycine 500mg', 'Érythromycine', '[\"Ery\",\"Erythrocin\",\"Abboticine\",\"Erythromycin\"]', 'Antibiotique (macrolide)', 'Alternative pénicillines, coqueluche, infections à Legionella.', 1, 0, '2026-04-10 07:27:35', NULL),
(23, 'Furosémide 40mg', 'Furosémide', '[\"Lasilix\",\"Lasix\",\"Furosemide\",\"Frusemide\"]', 'Diurétique de l anse', 'Œdèmes d origine cardiaque, hépatique ou rénale, HTA.', 1, 0, '2026-04-10 07:27:35', NULL),
(24, 'Atorvastatine 20mg', 'Atorvastatine calcique', '[\"Tahor\",\"Lipitor\",\"Torvast\",\"Atoris\"]', 'Hypolipémiant (statine)', 'Hypercholestérolémie, prévention cardiovasculaire.', 1, 0, '2026-04-10 07:27:35', NULL),
(25, 'Hydroxychloroquine 200mg', 'Hydroxychloroquine sulfate', '[\"Plaquenil\",\"Axemal\",\"Quinoric\"]', 'Antipaludéen / Immunomodulateur', 'Paludisme (prophylaxie), lupus, polyarthrite rhumatoïde.', 1, 0, '2026-04-10 07:27:35', NULL),
(26, 'Tétracycline pommade 3%', 'Tétracycline chlorhydrate', '[\"Auréomycine pommade\",\"Terramycine oculaire\"]', 'Antibiotique topique (tétracycline)', 'Conjonctivites, infections cutanées superficielles, trachome.', 0, 0, '2026-04-10 07:27:35', NULL),
(27, 'Solution SRO sachet', 'Sels de réhydratation orale', '[\"SRO\",\"Soluté réhydratant\",\"ORS\",\"Electrolytes\"]', 'Antideshydratant', 'Réhydratation orale lors de diarrhée et vomissements.', 0, 0, '2026-04-10 07:27:35', NULL),
(28, 'Vitamine B complexe', 'Thiamine + Riboflavine + Niacine + B6 + B12', '[\"B-Complex\",\"Bévitine\",\"Polybion\",\"Neurobion\"]', 'Supplément vitamines B', 'Carences vitaminiques, neuropathies périphériques.', 0, 0, '2026-04-10 07:27:35', NULL),
(29, 'Kétoprofène 100mg', 'Kétoprofène', '[\"Profénid\",\"Ketum\",\"Toprec\",\"Ketopro\"]', 'AINS', 'Douleurs et inflammations post-traumatiques, dysménorrhée.', 0, 0, '2026-04-10 07:27:35', NULL),
(30, 'Tramadol 50mg', 'Tramadol chlorhydrate', '[\"Contramal\",\"Topalgic\",\"Tramadolum\"]', 'Analgésique opioïde faible', 'Douleurs modérées à sévères.', 1, 1, '2026-04-10 07:27:35', NULL);

-- --------------------------------------------------------

--
-- Table structure for table `password_reset_tokens`
--

CREATE TABLE `password_reset_tokens` (
  `id` int(11) NOT NULL,
  `user_id` int(11) NOT NULL,
  `token` varchar(255) NOT NULL,
  `expires_at` datetime NOT NULL,
  `is_used` tinyint(1) NOT NULL DEFAULT 0,
  `created_at` datetime NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Tokens de réinitialisation de mot de passe';

--
-- Dumping data for table `password_reset_tokens`
--

INSERT INTO `password_reset_tokens` (`id`, `user_id`, `token`, `expires_at`, `is_used`, `created_at`) VALUES
(1, 2, 'PkDMRkOG0Ap3Q89bvzFA-n3W_BPt8bHfPp-7Qkby88yj_EAUjBBZhirypR3JQJZV', '2026-04-10 10:50:14', 0, '2026-04-10 08:50:14');

-- --------------------------------------------------------

--
-- Table structure for table `pharmacies`
--

CREATE TABLE `pharmacies` (
  `id` int(11) NOT NULL,
  `name` varchar(255) NOT NULL,
  `address` text DEFAULT NULL COMMENT 'Repère visuel camerounais',
  `latitude` decimal(10,8) NOT NULL COMMENT 'Bornes Cameroun : 1.6 à 13.1',
  `longitude` decimal(11,8) NOT NULL COMMENT 'Bornes Cameroun : 8.4 à 16.2',
  `phone` varchar(20) DEFAULT NULL,
  `whatsapp_number` varchar(20) DEFAULT NULL COMMENT 'WhatsApp dominant au Cameroun',
  `owner_user_id` int(11) DEFAULT NULL,
  `is_active` tinyint(1) NOT NULL DEFAULT 1,
  `licence_document_path` varchar(500) DEFAULT NULL,
  `verification_status` enum('pending','verified','rejected') NOT NULL DEFAULT 'pending',
  `verified_by` int(11) DEFAULT NULL,
  `verified_at` datetime DEFAULT NULL,
  `reliability_score` decimal(3,2) NOT NULL DEFAULT 1.00 COMMENT '0.00 à 1.00',
  `report_count` int(11) NOT NULL DEFAULT 0 COMMENT 'Signalements patients reçus',
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime DEFAULT NULL ON UPDATE current_timestamp(),
  `deleted_at` datetime DEFAULT NULL,
  `api_key` varchar(100) DEFAULT NULL COMMENT 'Ancienne clé API pk_live (migrer vers pharmacy_api_keys)',
  `api_secret_hash` varchar(255) DEFAULT NULL COMMENT 'Hash SHA-256 ancienne clé API (migrer vers pharmacy_api_keys)'
) ;

--
-- Dumping data for table `pharmacies`
--

INSERT INTO `pharmacies` (`id`, `name`, `address`, `latitude`, `longitude`, `phone`, `whatsapp_number`, `owner_user_id`, `is_active`, `licence_document_path`, `verification_status`, `verified_by`, `verified_at`, `reliability_score`, `report_count`, `created_at`, `updated_at`, `deleted_at`, `api_key`, `api_secret_hash`) VALUES
(1, 'Pharmacie du Centre', 'Avenue Kennedy, en face du marché central, Yaoundé', 3.86734800, 11.51820000, '+237222000101', '+237699000101', 3, 1, NULL, 'verified', 2, '2026-01-15 10:00:00', 0.95, 0, '2026-01-14 08:00:00', NULL, NULL, NULL, NULL),
(2, 'Pharmacie Bastos', 'Quartier Bastos, rue 1.820, près de l ambassade de France, Yaoundé', 3.88010000, 11.51390000, '+237222000102', '+237699000102', NULL, 1, NULL, 'verified', 2, '2026-01-16 10:00:00', 0.90, 0, '2026-01-15 08:00:00', NULL, NULL, NULL, NULL),
(3, 'Pharmacie Mokolo', 'Marché Mokolo, bâtiment bleu, entrée principale, Yaoundé', 3.87260000, 11.50800000, '+237222000103', '+237699000103', NULL, 1, NULL, 'verified', 2, '2026-01-17 10:00:00', 0.88, 0, '2026-01-16 08:00:00', NULL, NULL, NULL, NULL),
(4, 'Pharmacie Nlongkak', 'Carrefour Nlongkak, face à la station Total, Yaoundé', 3.85900000, 11.52400000, '+237222000104', NULL, NULL, 1, NULL, 'pending', NULL, NULL, 1.00, 0, '2026-02-01 08:00:00', NULL, NULL, NULL, NULL),
(5, 'Pharmacie Essos', 'Quartier Essos, rue des écoles, Yaoundé', 3.84150000, 11.53200000, '+237222000105', '+237699000105', NULL, 1, NULL, 'verified', 2, '2026-02-05 10:00:00', 0.92, 0, '2026-02-04 08:00:00', NULL, NULL, NULL, NULL),
(6, 'Pharmacie Bonamoussadi', 'Bonamoussadi, face à l école publique, Douala', 4.07000000, 9.73500000, '+237233000201', '+237699000201', 4, 1, NULL, 'verified', 2, '2026-01-20 10:00:00', 0.97, 0, '2026-01-19 08:00:00', NULL, NULL, NULL, NULL),
(7, 'Pharmacie Akwa', 'Boulevard de la Liberté, Akwa, Douala', 4.04800000, 9.70120000, '+237233000202', '+237699000202', NULL, 1, NULL, 'verified', 2, '2026-01-21 10:00:00', 0.91, 0, '2026-01-20 08:00:00', NULL, NULL, NULL, NULL),
(8, 'Pharmacie Deido', 'Marché de Deido, près de la gare routière, Douala', 4.05600000, 9.71800000, '+237233000203', '+237699000203', NULL, 1, NULL, 'verified', 2, '2026-01-22 10:00:00', 0.85, 0, '2026-01-21 08:00:00', NULL, NULL, NULL, NULL),
(9, 'Pharmacie Bonapriso', 'Rue Joss, Bonapriso, Douala', 4.03500000, 9.69900000, '+237233000204', NULL, NULL, 1, NULL, 'pending', NULL, NULL, 1.00, 0, '2026-02-10 08:00:00', NULL, NULL, NULL, NULL),
(10, 'Pharmacie Bépanda', 'Carrefour Bépanda, face à la station Tradex, Douala', 4.06200000, 9.72900000, '+237233000205', '+237699000205', NULL, 1, NULL, 'verified', 2, '2026-02-15 10:00:00', 0.89, 0, '2026-02-14 08:00:00', NULL, NULL, NULL, NULL),
(11, 'Pharmacie du Centre', 'Avenue Kennedy, en face du marché central, Yaoundé', 3.86734800, 11.51820000, '+237222000101', '+237699000101', 3, 1, NULL, 'verified', 2, '2026-01-15 10:00:00', 0.95, 0, '2026-01-14 08:00:00', NULL, NULL, NULL, NULL),
(12, 'Pharmacie Bastos', 'Quartier Bastos, rue 1.820, près de l ambassade de France, Yaoundé', 3.88010000, 11.51390000, '+237222000102', '+237699000102', NULL, 1, NULL, 'verified', 2, '2026-01-16 10:00:00', 0.90, 0, '2026-01-15 08:00:00', NULL, NULL, NULL, NULL),
(13, 'Pharmacie Mokolo', 'Marché Mokolo, bâtiment bleu, entrée principale, Yaoundé', 3.87260000, 11.50800000, '+237222000103', '+237699000103', NULL, 1, NULL, 'verified', 2, '2026-01-17 10:00:00', 0.88, 0, '2026-01-16 08:00:00', NULL, NULL, NULL, NULL),
(14, 'Pharmacie Nlongkak', 'Carrefour Nlongkak, face à la station Total, Yaoundé', 3.85900000, 11.52400000, '+237222000104', NULL, NULL, 1, NULL, 'pending', NULL, NULL, 1.00, 0, '2026-02-01 08:00:00', NULL, NULL, NULL, NULL),
(15, 'Pharmacie Essos', 'Quartier Essos, rue des écoles, Yaoundé', 3.84150000, 11.53200000, '+237222000105', '+237699000105', NULL, 1, NULL, 'verified', 2, '2026-02-05 10:00:00', 0.92, 0, '2026-02-04 08:00:00', NULL, NULL, NULL, NULL),
(16, 'Pharmacie Bonamoussadi', 'Bonamoussadi, face à l école publique, Douala', 4.07000000, 9.73500000, '+237233000201', '+237699000201', 4, 1, NULL, 'verified', 2, '2026-01-20 10:00:00', 0.97, 0, '2026-01-19 08:00:00', NULL, NULL, NULL, NULL),
(17, 'Pharmacie Akwa', 'Boulevard de la Liberté, Akwa, Douala', 4.04800000, 9.70120000, '+237233000202', '+237699000202', NULL, 1, NULL, 'verified', 2, '2026-01-21 10:00:00', 0.91, 0, '2026-01-20 08:00:00', NULL, NULL, NULL, NULL),
(18, 'Pharmacie Deido', 'Marché de Deido, près de la gare routière, Douala', 4.05600000, 9.71800000, '+237233000203', '+237699000203', NULL, 1, NULL, 'verified', 2, '2026-01-22 10:00:00', 0.85, 0, '2026-01-21 08:00:00', NULL, NULL, NULL, NULL),
(19, 'Pharmacie Bonapriso', 'Rue Joss, Bonapriso, Douala', 4.03500000, 9.69900000, '+237233000204', NULL, NULL, 1, NULL, 'pending', NULL, NULL, 1.00, 0, '2026-02-10 08:00:00', NULL, NULL, NULL, NULL),
(20, 'Pharmacie Bépanda', 'Carrefour Bépanda, face à la station Tradex, Douala', 4.06200000, 9.72900000, '+237233000205', '+237699000205', NULL, 1, NULL, 'verified', 2, '2026-02-15 10:00:00', 0.89, 0, '2026-02-14 08:00:00', NULL, NULL, NULL, NULL);

-- --------------------------------------------------------

--
-- Table structure for table `pharmacy_api_keys`
--

CREATE TABLE `pharmacy_api_keys` (
  `id` int(11) NOT NULL,
  `pharmacy_id` int(11) NOT NULL,
  `api_key` varchar(100) NOT NULL COMMENT 'Clé publique pk_live_xxx',
  `api_secret_hash` varchar(255) NOT NULL COMMENT 'Hash SHA-256 du secret sk_live_xxx',
  `is_active` tinyint(1) NOT NULL DEFAULT 1,
  `last_used_at` datetime DEFAULT NULL COMMENT 'Dernière utilisation',
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `created_by` int(11) DEFAULT NULL COMMENT 'Admin qui a généré la clé',
  `revoked_at` datetime DEFAULT NULL COMMENT 'Date de révocation',
  `revoked_by` int(11) DEFAULT NULL COMMENT 'Admin qui a révoqué',
  `revoked_reason` text DEFAULT NULL COMMENT 'Motif de révocation'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Clés API pour intégration pharmacies partenaires';

-- --------------------------------------------------------

--
-- Table structure for table `pharmacy_stocks`
--

CREATE TABLE `pharmacy_stocks` (
  `id` int(11) NOT NULL,
  `pharmacy_id` int(11) NOT NULL,
  `medication_id` int(11) NOT NULL,
  `quantity` int(11) NOT NULL DEFAULT 0,
  `price_fcfa` int(11) NOT NULL COMMENT 'FCFA entier — JAMAIS Float',
  `threshold_alert` int(11) NOT NULL DEFAULT 10 COMMENT 'Alerte si quantity <= threshold',
  `updated_at` datetime NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  `deleted_at` datetime DEFAULT NULL
) ;

--
-- Dumping data for table `pharmacy_stocks`
--

INSERT INTO `pharmacy_stocks` (`id`, `pharmacy_id`, `medication_id`, `quantity`, `price_fcfa`, `threshold_alert`, `updated_at`, `deleted_at`) VALUES
(1, 1, 1, 500, 350, 50, '2026-04-10 08:17:52', NULL),
(2, 1, 2, 80, 3500, 10, '2026-04-10 08:17:52', NULL),
(3, 1, 3, 200, 800, 20, '2026-04-10 08:17:52', NULL),
(4, 1, 6, 150, 500, 15, '2026-04-10 08:17:52', NULL),
(5, 1, 7, 100, 1200, 10, '2026-04-10 08:17:52', NULL),
(6, 1, 27, 300, 250, 30, '2026-04-10 08:17:52', NULL),
(7, 2, 1, 300, 400, 30, '2026-04-10 08:17:52', NULL),
(8, 2, 2, 120, 3800, 10, '2026-04-10 08:17:52', NULL),
(9, 2, 4, 180, 900, 20, '2026-04-10 08:17:52', NULL),
(10, 2, 8, 60, 2500, 10, '2026-04-10 08:17:52', NULL),
(11, 2, 9, 100, 2000, 10, '2026-04-10 08:17:52', NULL),
(12, 2, 14, 200, 600, 20, '2026-04-10 08:17:52', NULL),
(13, 3, 1, 800, 300, 50, '2026-04-10 08:17:52', NULL),
(14, 3, 3, 250, 750, 25, '2026-04-10 08:17:52', NULL),
(15, 3, 5, 40, 4500, 5, '2026-04-10 08:17:52', NULL),
(16, 3, 17, 200, 700, 20, '2026-04-10 08:17:52', NULL),
(17, 3, 21, 400, 200, 40, '2026-04-10 08:17:52', NULL),
(18, 3, 26, 150, 250, 20, '2026-04-10 08:17:52', NULL),
(19, 5, 2, 50, 3600, 10, '2026-04-10 08:17:52', NULL),
(20, 5, 7, 120, 1100, 10, '2026-04-10 08:17:52', NULL),
(21, 5, 10, 20, 12000, 5, '2026-04-10 08:17:52', NULL),
(22, 5, 11, 100, 1500, 10, '2026-04-10 08:17:52', NULL),
(23, 5, 15, 80, 1800, 10, '2026-04-10 08:17:52', NULL),
(24, 6, 1, 600, 350, 50, '2026-04-10 08:17:52', NULL),
(25, 6, 2, 150, 3500, 15, '2026-04-10 08:17:52', NULL),
(26, 6, 3, 300, 780, 30, '2026-04-10 08:17:52', NULL),
(27, 6, 6, 200, 480, 20, '2026-04-10 08:17:52', NULL),
(28, 6, 13, 120, 1800, 10, '2026-04-10 08:17:52', NULL),
(29, 6, 16, 100, 5500, 10, '2026-04-10 08:17:52', NULL),
(30, 7, 1, 450, 380, 40, '2026-04-10 08:17:52', NULL),
(31, 7, 4, 200, 850, 20, '2026-04-10 08:17:52', NULL),
(32, 7, 8, 90, 2600, 10, '2026-04-10 08:17:52', NULL),
(33, 7, 12, 70, 2200, 10, '2026-04-10 08:17:52', NULL),
(34, 7, 23, 60, 3000, 10, '2026-04-10 08:17:52', NULL),
(35, 7, 24, 50, 5000, 10, '2026-04-10 08:17:52', NULL),
(36, 8, 1, 350, 320, 40, '2026-04-10 08:17:52', NULL),
(37, 8, 5, 30, 4800, 5, '2026-04-10 08:17:52', NULL),
(38, 8, 9, 130, 1900, 15, '2026-04-10 08:17:52', NULL),
(39, 8, 18, 300, 1500, 30, '2026-04-10 08:17:52', NULL),
(40, 8, 19, 500, 400, 50, '2026-04-10 08:17:52', NULL),
(41, 8, 20, 400, 600, 40, '2026-04-10 08:17:52', NULL),
(42, 10, 1, 700, 330, 50, '2026-04-10 08:17:52', NULL),
(43, 10, 2, 100, 3550, 10, '2026-04-10 08:17:52', NULL),
(44, 10, 3, 280, 800, 25, '2026-04-10 08:17:52', NULL),
(45, 10, 6, 180, 460, 20, '2026-04-10 08:17:52', NULL),
(46, 10, 28, 250, 800, 25, '2026-04-10 08:17:52', NULL),
(47, 10, 29, 160, 700, 15, '2026-04-10 08:17:52', NULL);

-- --------------------------------------------------------

--
-- Table structure for table `prescriptions`
--

CREATE TABLE `prescriptions` (
  `id` int(11) NOT NULL,
  `user_id` int(11) NOT NULL,
  `image_path` varchar(500) DEFAULT NULL,
  `notes` text DEFAULT NULL,
  `status` enum('pending','reviewed') NOT NULL DEFAULT 'pending',
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `deleted_at` datetime DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Ordonnances uploadées par les patients';

-- --------------------------------------------------------

--
-- Table structure for table `refresh_tokens`
--

CREATE TABLE `refresh_tokens` (
  `id` int(11) NOT NULL,
  `user_id` int(11) NOT NULL,
  `token` varchar(500) NOT NULL,
  `expires_at` datetime NOT NULL,
  `is_revoked` tinyint(1) NOT NULL DEFAULT 0,
  `ip_address` varchar(45) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Refresh tokens JWT';

--
-- Dumping data for table `refresh_tokens`
--

INSERT INTO `refresh_tokens` (`id`, `user_id`, `token`, `expires_at`, `is_revoked`, `ip_address`, `created_at`) VALUES
(1, 2, 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIyIiwiZW1haWwiOiJhZG1pbkBwaGFybWFnZW8uY20iLCJyb2xlIjoiYWRtaW4iLCJleHAiOjE3NzY0MTIyMzgsInR5cGUiOiJyZWZyZXNoIn0.e82-E-oQkQR2lF_2YSewXgsg3zchrQXKD1I4AqPYfNs', '2026-04-17 07:50:38', 0, '127.0.0.1', '2026-04-10 07:50:38'),
(2, 2, 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIyIiwiZW1haWwiOiJhZG1pbkBwaGFybWFnZW8uY20iLCJyb2xlIjoiYWRtaW4iLCJleHAiOjE3NzY0MTI4NjMsInR5cGUiOiJyZWZyZXNoIn0.y_5VM3T4ToQmqugsxrk_RcZHqPM70b6tPGAlynwVgy4', '2026-04-17 08:01:03', 0, '127.0.0.1', '2026-04-10 08:01:03'),
(3, 2, 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIyIiwiZW1haWwiOiJhZG1pbkBwaGFybWFnZW8uY20iLCJyb2xlIjoiYWRtaW4iLCJleHAiOjE3NzY0MTI5NjksInR5cGUiOiJyZWZyZXNoIn0.cVgqJj3wfXZMEnpp8O22YiPSn1mZHnFbssU1uBQe-X8', '2026-04-17 08:02:49', 0, '127.0.0.1', '2026-04-10 08:02:49'),
(4, 1, 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxIiwiZW1haWwiOiJzdXBlcmFkbWluQHBoYXJtYWdlby5jbSIsInJvbGUiOiJzdXBlcl9hZG1pbiIsImV4cCI6MTc3NjQxMzMwMywidHlwZSI6InJlZnJlc2gifQ.6h0oLhpMU7efvcu10zfIqkEMA2EQmF09mHakU37neWM', '2026-04-17 08:08:23', 0, '127.0.0.1', '2026-04-10 08:08:23'),
(5, 2, 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIyIiwiZW1haWwiOiJhZG1pbkBwaGFybWFnZW8uY20iLCJyb2xlIjoiYWRtaW4iLCJleHAiOjE3NzY0MTMzMDcsInR5cGUiOiJyZWZyZXNoIn0.fZSrxUVytEQOlcfqgENLvCUT2moB51KHi_nYezYYEE4', '2026-04-17 08:08:27', 0, '127.0.0.1', '2026-04-10 08:08:27'),
(6, 3, 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIzIiwiZW1haWwiOiJwaGFybS55YW91bmRlQHBoYXJtYWdlby5jbSIsInJvbGUiOiJwaGFybWFjaWVuIiwiZXhwIjoxNzc2NDEzMzA3LCJ0eXBlIjoicmVmcmVzaCJ9.1P024A5F4mrFRH84wPw67QAr8MQiUX5D5Vxmmi1YZfs', '2026-04-17 08:08:27', 0, '127.0.0.1', '2026-04-10 08:08:27'),
(7, 4, 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI0IiwiZW1haWwiOiJwaGFybS5kb3VhbGFAcGhhcm1hZ2VvLmNtIiwicm9sZSI6InBoYXJtYWNpZW4iLCJleHAiOjE3NzY0MTMzMDgsInR5cGUiOiJyZWZyZXNoIn0.MlX8HYuTOkfzA2CBi_KrNEqg0dbJSc-Z43a7c0LpLGE', '2026-04-17 08:08:28', 0, '127.0.0.1', '2026-04-10 08:08:28'),
(8, 5, 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1IiwiZW1haWwiOiJwYXRpZW50MUBnbWFpbC5jb20iLCJyb2xlIjoicGF0aWVudCIsImV4cCI6MTc3NjQxMzMwOCwidHlwZSI6InJlZnJlc2gifQ.VCVOH5M_Q36SVR3mde3hjaY-2cQnjf7AtFR7w65C2LA', '2026-04-17 08:08:28', 0, '127.0.0.1', '2026-04-10 08:08:28'),
(9, 2, 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIyIiwiZW1haWwiOiJhZG1pbkBwaGFybWFnZW8uY20iLCJyb2xlIjoiYWRtaW4iLCJleHAiOjE3NzY0MTM3NjYsInR5cGUiOiJyZWZyZXNoIn0.qGTU33DvrDZDDCotf1MDeOSVzVOCs8QeaNFTJhNCbzw', '2026-04-17 08:16:06', 0, '127.0.0.1', '2026-04-10 08:16:06'),
(10, 2, 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIyIiwiZW1haWwiOiJhZG1pbkBwaGFybWFnZW8uY20iLCJyb2xlIjoiYWRtaW4iLCJleHAiOjE3NzY0MTM4OTUsInR5cGUiOiJyZWZyZXNoIn0.yu9h8uafjkBkxC2FRM2Swv-RkCFnzmXEUjPbXW7DQ_Q', '2026-04-17 08:18:15', 0, '127.0.0.1', '2026-04-10 08:18:15'),
(11, 2, 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIyIiwiZW1haWwiOiJhZG1pbkBwaGFybWFnZW8uY20iLCJyb2xlIjoiYWRtaW4iLCJleHAiOjE3NzY0MTQ0MjMsInR5cGUiOiJyZWZyZXNoIn0.mTuVd8fYYSHmMNfsAbQmJzUdyHPQ7GqNMUpboQ8d92o', '2026-04-17 08:27:03', 0, '127.0.0.1', '2026-04-10 08:27:03'),
(12, 2, 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIyIiwiZW1haWwiOiJhZG1pbkBwaGFybWFnZW8uY20iLCJyb2xlIjoiYWRtaW4iLCJleHAiOjE3NzY0MTQ2NzksInR5cGUiOiJyZWZyZXNoIn0.Wudw_BoLUFpTUC6VnSSvIy7YzIjHhmqFf9F67IKRfqA', '2026-04-17 08:31:19', 0, '127.0.0.1', '2026-04-10 08:31:19'),
(13, 2, 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIyIiwiZW1haWwiOiJhZG1pbkBwaGFybWFnZW8uY20iLCJyb2xlIjoiYWRtaW4iLCJleHAiOjE3NzY0MTU4MDUsInR5cGUiOiJyZWZyZXNoIn0.NnCRM_iMgL4pMhyXKd36jbI10QbEQPFideF7TCSU76Y', '2026-04-17 08:50:05', 1, '127.0.0.1', '2026-04-10 08:50:05'),
(14, 2, 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIyIiwiZW1haWwiOiJhZG1pbkBwaGFybWFnZW8uY20iLCJyb2xlIjoiYWRtaW4iLCJleHAiOjE3NzY0MTU4MDcsInR5cGUiOiJyZWZyZXNoIn0.BDEec8LywOLPyzW1Q9oLbupa0v5Yg1o1X6q7Xt4u-RM', '2026-04-17 08:50:07', 0, '127.0.0.1', '2026-04-10 08:50:07');

-- --------------------------------------------------------

--
-- Table structure for table `search_logs`
--

CREATE TABLE `search_logs` (
  `id` int(11) NOT NULL,
  `user_id` int(11) DEFAULT NULL COMMENT 'Visible seulement par l utilisateur',
  `medication_query` varchar(255) DEFAULT NULL,
  `latitude` decimal(10,8) DEFAULT NULL,
  `longitude` decimal(11,8) DEFAULT NULL,
  `results_count` int(11) NOT NULL DEFAULT 0,
  `created_at` datetime NOT NULL DEFAULT current_timestamp() COMMENT 'Suppression automatique après 90 jours via cron'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Historique des recherches — purge auto 90j';

-- --------------------------------------------------------

--
-- Table structure for table `stock_alerts`
--

CREATE TABLE `stock_alerts` (
  `id` int(11) NOT NULL,
  `pharmacy_id` int(11) NOT NULL,
  `medication_id` int(11) NOT NULL,
  `alert_type` enum('low_stock','out_of_stock','restocked') NOT NULL,
  `message` text DEFAULT NULL,
  `is_read` tinyint(1) NOT NULL DEFAULT 0,
  `created_at` datetime NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Alertes de stock (bas, rupture, réapprovisionnement)';

-- --------------------------------------------------------

--
-- Table structure for table `traffic_logs`
--

CREATE TABLE `traffic_logs` (
  `id` int(11) NOT NULL,
  `user_id` int(11) DEFAULT NULL COMMENT 'Utilisateur qui a demandé',
  `origin_lat` decimal(10,8) NOT NULL,
  `origin_lng` decimal(11,8) NOT NULL,
  `dest_lat` decimal(10,8) NOT NULL,
  `dest_lng` decimal(11,8) NOT NULL,
  `pharmacy_id` int(11) DEFAULT NULL COMMENT 'Pharmacie de destination',
  `distance_km` decimal(5,2) DEFAULT NULL COMMENT 'Distance calculée',
  `duration_min` int(11) DEFAULT NULL COMMENT 'Durée estimée (minutes)',
  `traffic_level` enum('light','moderate','heavy','severe') DEFAULT NULL,
  `mode` enum('driving','walking','bicycling') NOT NULL DEFAULT 'driving',
  `created_at` datetime NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Historique des requêtes de calcul d''itinéraire avec trafic';

-- --------------------------------------------------------

--
-- Table structure for table `users`
--

CREATE TABLE `users` (
  `id` int(11) NOT NULL,
  `email` varchar(255) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `first_name` varchar(100) NOT NULL,
  `last_name` varchar(100) NOT NULL,
  `phone` varchar(20) DEFAULT NULL COMMENT 'Format +237XXXXXXXXX',
  `role` enum('super_admin','admin','pharmacien','patient') NOT NULL DEFAULT 'patient',
  `is_active` tinyint(1) NOT NULL DEFAULT 1 COMMENT 'Compte actif/désactivé',
  `is_blacklisted` tinyint(1) NOT NULL DEFAULT 0 COMMENT 'Liste noire',
  `blacklist_reason` text DEFAULT NULL COMMENT 'Motif de mise en liste noire',
  `blacklisted_at` datetime DEFAULT NULL COMMENT 'Date de mise en liste noire',
  `blacklisted_by` int(11) DEFAULT NULL COMMENT 'Admin qui a blacklisté',
  `is_verified` tinyint(1) NOT NULL DEFAULT 0 COMMENT 'Pharmacien vérifié par admin',
  `avatar_url` varchar(500) DEFAULT NULL,
  `device_push_token` varchar(500) DEFAULT NULL COMMENT 'Token push Capacitor/Firebase',
  `accepted_terms_at` datetime DEFAULT NULL COMMENT 'Date acceptation CGU (obligatoire)',
  `last_login_at` datetime DEFAULT NULL COMMENT 'Dernière connexion réussie',
  `last_login_ip` varchar(45) DEFAULT NULL COMMENT 'IP dernière connexion (IPv6 ready)',
  `login_count` int(11) NOT NULL DEFAULT 0 COMMENT 'Nombre total de connexions',
  `failed_login_count` int(11) NOT NULL DEFAULT 0 COMMENT 'Tentatives échouées consécutives',
  `locked_until` datetime DEFAULT NULL COMMENT 'Verrouillage temporaire brute-force',
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime DEFAULT NULL ON UPDATE current_timestamp(),
  `deleted_at` datetime DEFAULT NULL COMMENT 'Soft delete UNIQUEMENT'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Comptes utilisateurs PharmaGeo CM';

--
-- Dumping data for table `users`
--

INSERT INTO `users` (`id`, `email`, `password_hash`, `first_name`, `last_name`, `phone`, `role`, `is_active`, `is_blacklisted`, `blacklist_reason`, `blacklisted_at`, `blacklisted_by`, `is_verified`, `avatar_url`, `device_push_token`, `accepted_terms_at`, `last_login_at`, `last_login_ip`, `login_count`, `failed_login_count`, `locked_until`, `created_at`, `updated_at`, `deleted_at`) VALUES
(1, 'superadmin@pharmageo.cm', '$2b$12$MQ8r7BwVEJ5BErxyqTXQAORgzheBjU0vFa.UfxVfuEyUwwRpVLtKO', 'Nathan', 'Ketsiam', '+237699000001', 'super_admin', 1, 0, NULL, NULL, NULL, 1, NULL, NULL, '2026-01-01 08:00:00', '2026-04-10 08:08:23', '127.0.0.1', 1, 0, NULL, '2026-01-01 08:00:00', '2026-04-10 08:08:23', NULL),
(2, 'admin@pharmageo.cm', '$2b$12$MQ8r7BwVEJ5BErxyqTXQAORgzheBjU0vFa.UfxVfuEyUwwRpVLtKO', 'Marie', 'Ngono', '+237699000002', 'admin', 1, 0, NULL, NULL, NULL, 1, NULL, NULL, '2026-01-05 09:00:00', '2026-04-10 08:50:05', '127.0.0.1', 9, 0, NULL, '2026-01-05 09:00:00', '2026-04-10 08:50:05', NULL),
(3, 'pharm.yaounde@pharmageo.cm', '$2b$12$MQ8r7BwVEJ5BErxyqTXQAORgzheBjU0vFa.UfxVfuEyUwwRpVLtKO', 'Paul', 'Mbarga', '+237677000010', 'pharmacien', 1, 0, NULL, NULL, NULL, 1, NULL, NULL, '2026-01-10 10:00:00', '2026-04-10 08:08:27', '127.0.0.1', 1, 0, NULL, '2026-01-10 10:00:00', '2026-04-10 08:08:27', NULL),
(4, 'pharm.douala@pharmageo.cm', '$2b$12$MQ8r7BwVEJ5BErxyqTXQAORgzheBjU0vFa.UfxVfuEyUwwRpVLtKO', 'Sophie', 'Bikele', '+237677000020', 'pharmacien', 1, 0, NULL, NULL, NULL, 1, NULL, NULL, '2026-01-12 11:00:00', '2026-04-10 08:08:28', '127.0.0.1', 1, 0, NULL, '2026-01-12 11:00:00', '2026-04-10 08:08:28', NULL),
(5, 'patient1@gmail.com', '$2b$12$MQ8r7BwVEJ5BErxyqTXQAORgzheBjU0vFa.UfxVfuEyUwwRpVLtKO', 'Jean', 'Fotso', '+237655000101', 'patient', 1, 0, NULL, NULL, NULL, 0, NULL, NULL, '2026-02-01 14:00:00', '2026-04-10 08:08:28', '127.0.0.1', 1, 0, NULL, '2026-02-01 14:00:00', '2026-04-10 08:08:28', NULL),
(6, 'patient2@yahoo.fr', '$2b$12$MQ8r7BwVEJ5BErxyqTXQAORgzheBjU0vFa.UfxVfuEyUwwRpVLtKO', 'Awa', 'Nkolo', '+237655000202', 'patient', 1, 0, NULL, NULL, NULL, 0, NULL, NULL, '2026-02-10 16:00:00', NULL, NULL, 0, 0, NULL, '2026-02-10 16:00:00', '2026-04-10 09:05:13', NULL),
(7, 'patient3@outlook.com', '$2b$12$MQ8r7BwVEJ5BErxyqTXQAORgzheBjU0vFa.UfxVfuEyUwwRpVLtKO', 'Eric', 'Talla', '+237655000303', 'patient', 1, 0, NULL, NULL, NULL, 0, NULL, NULL, '2026-03-01 09:30:00', NULL, NULL, 0, 0, NULL, '2026-03-01 09:30:00', '2026-04-10 09:05:13', NULL),
(15, 'testuser1775811009@gmail.com', '$2b$12$1oMcgqQTxLxoY6mu9ADqKecS4DxZMAgDoWIeYsTlj0./Tqx6lgjZ2', 'Test', 'User', '+237123456789', 'patient', 1, 0, NULL, NULL, NULL, 0, NULL, NULL, '2026-04-10 08:50:12', NULL, NULL, 0, 0, NULL, '2026-04-10 08:50:12', NULL, NULL);

-- --------------------------------------------------------

--
-- Stand-in structure for view `v_medication_search`
-- (See below for the actual view)
--
CREATE TABLE `v_medication_search` (
`medication_id` int(11)
,`medication_name` varchar(255)
,`dci` varchar(255)
,`category` varchar(100)
,`pharmacy_id` int(11)
,`pharmacy_name` varchar(255)
,`latitude` decimal(10,8)
,`longitude` decimal(11,8)
,`pharmacy_address` text
,`pharmacy_phone` varchar(20)
,`whatsapp_number` varchar(20)
,`quantity` int(11)
,`price_fcfa` int(11)
,`stock_updated_at` datetime
,`stock_status` varchar(12)
,`hours_since_update` bigint(21)
);

-- --------------------------------------------------------

--
-- Stand-in structure for view `v_verified_pharmacies`
-- (See below for the actual view)
--
CREATE TABLE `v_verified_pharmacies` (
`id` int(11)
,`name` varchar(255)
,`address` text
,`latitude` decimal(10,8)
,`longitude` decimal(11,8)
,`phone` varchar(20)
,`whatsapp_number` varchar(20)
,`verification_status` enum('pending','verified','rejected')
,`reliability_score` decimal(3,2)
,`owner_user_id` int(11)
,`owner_first_name` varchar(100)
,`owner_last_name` varchar(100)
,`owner_email` varchar(255)
,`owner_phone` varchar(20)
,`total_products` bigint(21)
,`products_in_stock` decimal(22,0)
,`stock_availability_pct` decimal(28,2)
);

-- --------------------------------------------------------

--
-- Structure for view `v_medication_search`
--
DROP TABLE IF EXISTS `v_medication_search`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `v_medication_search`  AS SELECT `m`.`id` AS `medication_id`, `m`.`name` AS `medication_name`, `m`.`dci` AS `dci`, `m`.`category` AS `category`, `p`.`id` AS `pharmacy_id`, `p`.`name` AS `pharmacy_name`, `p`.`latitude` AS `latitude`, `p`.`longitude` AS `longitude`, `p`.`address` AS `pharmacy_address`, `p`.`phone` AS `pharmacy_phone`, `p`.`whatsapp_number` AS `whatsapp_number`, `ps`.`quantity` AS `quantity`, `ps`.`price_fcfa` AS `price_fcfa`, `ps`.`updated_at` AS `stock_updated_at`, CASE WHEN `ps`.`quantity` = 0 THEN 'out_of_stock' WHEN `ps`.`quantity` <= `ps`.`threshold_alert` THEN 'low_stock' ELSE 'in_stock' END AS `stock_status`, timestampdiff(HOUR,`ps`.`updated_at`,current_timestamp()) AS `hours_since_update` FROM ((`medications` `m` join `pharmacy_stocks` `ps` on(`m`.`id` = `ps`.`medication_id` and `ps`.`deleted_at` is null)) join `pharmacies` `p` on(`ps`.`pharmacy_id` = `p`.`id` and `p`.`deleted_at` is null and `p`.`verification_status` = 'verified')) WHERE `m`.`deleted_at` is null AND `m`.`controlled_substance` = 0 ;

-- --------------------------------------------------------

--
-- Structure for view `v_verified_pharmacies`
--
DROP TABLE IF EXISTS `v_verified_pharmacies`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `v_verified_pharmacies`  AS SELECT `p`.`id` AS `id`, `p`.`name` AS `name`, `p`.`address` AS `address`, `p`.`latitude` AS `latitude`, `p`.`longitude` AS `longitude`, `p`.`phone` AS `phone`, `p`.`whatsapp_number` AS `whatsapp_number`, `p`.`verification_status` AS `verification_status`, `p`.`reliability_score` AS `reliability_score`, `p`.`owner_user_id` AS `owner_user_id`, `u`.`first_name` AS `owner_first_name`, `u`.`last_name` AS `owner_last_name`, `u`.`email` AS `owner_email`, `u`.`phone` AS `owner_phone`, count(`ps`.`id`) AS `total_products`, sum(case when `ps`.`quantity` > 0 then 1 else 0 end) AS `products_in_stock`, round(sum(case when `ps`.`quantity` > 0 then 1 else 0 end) / count(`ps`.`id`) * 100,2) AS `stock_availability_pct` FROM ((`pharmacies` `p` left join `users` `u` on(`p`.`owner_user_id` = `u`.`id`)) left join `pharmacy_stocks` `ps` on(`p`.`id` = `ps`.`pharmacy_id` and `ps`.`deleted_at` is null)) WHERE `p`.`deleted_at` is null AND `p`.`verification_status` = 'verified' GROUP BY `p`.`id` ;

--
-- Indexes for dumped tables
--

--
-- Indexes for table `audit_logs`
--
ALTER TABLE `audit_logs`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_audit_user` (`user_id`,`created_at`),
  ADD KEY `idx_audit_action` (`action`,`created_at`),
  ADD KEY `idx_audit_table` (`table_name`,`record_id`),
  ADD KEY `idx_audit_date` (`created_at`);

--
-- Indexes for table `connection_logs`
--
ALTER TABLE `connection_logs`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_connlogs_user` (`user_id`,`created_at`),
  ADD KEY `idx_connlogs_event` (`event_type`,`created_at`),
  ADD KEY `idx_connlogs_ip` (`ip_address`,`created_at`);

--
-- Indexes for table `data_error_reports`
--
ALTER TABLE `data_error_reports`
  ADD PRIMARY KEY (`id`),
  ADD KEY `fk_errreports_reporter` (`reporter_user_id`),
  ADD KEY `fk_errreports_medication` (`medication_id`),
  ADD KEY `idx_errreports_pharmacy` (`pharmacy_id`,`status`),
  ADD KEY `idx_errreports_status` (`status`,`auto_flagged`),
  ADD KEY `idx_errreports_created` (`created_at`);

--
-- Indexes for table `medications`
--
ALTER TABLE `medications`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_medications_controlled` (`controlled_substance`);
ALTER TABLE `medications` ADD FULLTEXT KEY `idx_medications_search` (`name`,`dci`,`aliases`);

--
-- Indexes for table `password_reset_tokens`
--
ALTER TABLE `password_reset_tokens`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `token` (`token`),
  ADD KEY `idx_pwreset_user` (`user_id`,`is_used`),
  ADD KEY `idx_pwreset_expires` (`expires_at`);

--
-- Indexes for table `pharmacies`
--
ALTER TABLE `pharmacies`
  ADD PRIMARY KEY (`id`),
  ADD KEY `fk_pharmacies_verified_by` (`verified_by`),
  ADD KEY `idx_pharmacies_location` (`latitude`,`longitude`),
  ADD KEY `idx_pharmacies_verification` (`verification_status`,`deleted_at`),
  ADD KEY `idx_pharmacies_owner` (`owner_user_id`);

--
-- Indexes for table `pharmacy_api_keys`
--
ALTER TABLE `pharmacy_api_keys`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `api_key` (`api_key`),
  ADD KEY `fk_api_keys_created_by` (`created_by`),
  ADD KEY `fk_api_keys_revoked_by` (`revoked_by`),
  ADD KEY `idx_api_keys_pharmacy` (`pharmacy_id`,`is_active`),
  ADD KEY `idx_api_keys_key` (`api_key`),
  ADD KEY `idx_api_keys_active` (`is_active`,`revoked_at`);

--
-- Indexes for table `pharmacy_stocks`
--
ALTER TABLE `pharmacy_stocks`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `uq_pharmacy_medication` (`pharmacy_id`,`medication_id`),
  ADD KEY `idx_stocks_pharmacy` (`pharmacy_id`,`deleted_at`),
  ADD KEY `idx_stocks_medication` (`medication_id`),
  ADD KEY `idx_stocks_quantity` (`quantity`);

--
-- Indexes for table `prescriptions`
--
ALTER TABLE `prescriptions`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_prescriptions_user` (`user_id`,`deleted_at`),
  ADD KEY `idx_prescriptions_status` (`status`,`created_at`);

--
-- Indexes for table `refresh_tokens`
--
ALTER TABLE `refresh_tokens`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `token` (`token`),
  ADD KEY `idx_reftok_user` (`user_id`,`is_revoked`);

--
-- Indexes for table `search_logs`
--
ALTER TABLE `search_logs`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_searchlogs_user` (`user_id`,`created_at`),
  ADD KEY `idx_searchlogs_created` (`created_at`);

--
-- Indexes for table `stock_alerts`
--
ALTER TABLE `stock_alerts`
  ADD PRIMARY KEY (`id`),
  ADD KEY `fk_alerts_medication` (`medication_id`),
  ADD KEY `idx_alerts_pharmacy` (`pharmacy_id`,`is_read`),
  ADD KEY `idx_alerts_created` (`created_at`);

--
-- Indexes for table `traffic_logs`
--
ALTER TABLE `traffic_logs`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_traffic_user` (`user_id`,`created_at`),
  ADD KEY `idx_traffic_pharmacy` (`pharmacy_id`,`created_at`),
  ADD KEY `idx_traffic_created` (`created_at`);

--
-- Indexes for table `users`
--
ALTER TABLE `users`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `email` (`email`),
  ADD KEY `fk_users_blacklisted_by` (`blacklisted_by`),
  ADD KEY `idx_users_email` (`email`),
  ADD KEY `idx_users_role` (`role`),
  ADD KEY `idx_users_active` (`is_active`,`deleted_at`),
  ADD KEY `idx_users_blacklisted` (`is_blacklisted`);

--
-- AUTO_INCREMENT for dumped tables
--

--
-- AUTO_INCREMENT for table `audit_logs`
--
ALTER TABLE `audit_logs`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=21;

--
-- AUTO_INCREMENT for table `connection_logs`
--
ALTER TABLE `connection_logs`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=29;

--
-- AUTO_INCREMENT for table `data_error_reports`
--
ALTER TABLE `data_error_reports`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `medications`
--
ALTER TABLE `medications`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=31;

--
-- AUTO_INCREMENT for table `password_reset_tokens`
--
ALTER TABLE `password_reset_tokens`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- AUTO_INCREMENT for table `pharmacies`
--
ALTER TABLE `pharmacies`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `pharmacy_api_keys`
--
ALTER TABLE `pharmacy_api_keys`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `pharmacy_stocks`
--
ALTER TABLE `pharmacy_stocks`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `prescriptions`
--
ALTER TABLE `prescriptions`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `refresh_tokens`
--
ALTER TABLE `refresh_tokens`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=15;

--
-- AUTO_INCREMENT for table `search_logs`
--
ALTER TABLE `search_logs`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `stock_alerts`
--
ALTER TABLE `stock_alerts`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `traffic_logs`
--
ALTER TABLE `traffic_logs`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `users`
--
ALTER TABLE `users`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=16;

--
-- Constraints for dumped tables
--

--
-- Constraints for table `audit_logs`
--
ALTER TABLE `audit_logs`
  ADD CONSTRAINT `fk_audit_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE SET NULL ON UPDATE CASCADE;

--
-- Constraints for table `connection_logs`
--
ALTER TABLE `connection_logs`
  ADD CONSTRAINT `fk_connlogs_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE SET NULL ON UPDATE CASCADE;

--
-- Constraints for table `data_error_reports`
--
ALTER TABLE `data_error_reports`
  ADD CONSTRAINT `fk_errreports_medication` FOREIGN KEY (`medication_id`) REFERENCES `medications` (`id`) ON DELETE SET NULL ON UPDATE CASCADE,
  ADD CONSTRAINT `fk_errreports_pharmacy` FOREIGN KEY (`pharmacy_id`) REFERENCES `pharmacies` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  ADD CONSTRAINT `fk_errreports_reporter` FOREIGN KEY (`reporter_user_id`) REFERENCES `users` (`id`) ON DELETE SET NULL ON UPDATE CASCADE;

--
-- Constraints for table `password_reset_tokens`
--
ALTER TABLE `password_reset_tokens`
  ADD CONSTRAINT `fk_pwreset_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE ON UPDATE CASCADE;

--
-- Constraints for table `pharmacies`
--
ALTER TABLE `pharmacies`
  ADD CONSTRAINT `fk_pharmacies_owner` FOREIGN KEY (`owner_user_id`) REFERENCES `users` (`id`) ON DELETE SET NULL ON UPDATE CASCADE,
  ADD CONSTRAINT `fk_pharmacies_verified_by` FOREIGN KEY (`verified_by`) REFERENCES `users` (`id`) ON DELETE SET NULL ON UPDATE CASCADE;

--
-- Constraints for table `pharmacy_api_keys`
--
ALTER TABLE `pharmacy_api_keys`
  ADD CONSTRAINT `fk_api_keys_created_by` FOREIGN KEY (`created_by`) REFERENCES `users` (`id`) ON DELETE SET NULL ON UPDATE CASCADE,
  ADD CONSTRAINT `fk_api_keys_pharmacy` FOREIGN KEY (`pharmacy_id`) REFERENCES `pharmacies` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  ADD CONSTRAINT `fk_api_keys_revoked_by` FOREIGN KEY (`revoked_by`) REFERENCES `users` (`id`) ON DELETE SET NULL ON UPDATE CASCADE;

--
-- Constraints for table `pharmacy_stocks`
--
ALTER TABLE `pharmacy_stocks`
  ADD CONSTRAINT `fk_stocks_medication` FOREIGN KEY (`medication_id`) REFERENCES `medications` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  ADD CONSTRAINT `fk_stocks_pharmacy` FOREIGN KEY (`pharmacy_id`) REFERENCES `pharmacies` (`id`) ON DELETE CASCADE ON UPDATE CASCADE;

--
-- Constraints for table `prescriptions`
--
ALTER TABLE `prescriptions`
  ADD CONSTRAINT `fk_prescriptions_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE ON UPDATE CASCADE;

--
-- Constraints for table `refresh_tokens`
--
ALTER TABLE `refresh_tokens`
  ADD CONSTRAINT `fk_reftok_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE ON UPDATE CASCADE;

--
-- Constraints for table `search_logs`
--
ALTER TABLE `search_logs`
  ADD CONSTRAINT `fk_searchlogs_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE SET NULL ON UPDATE CASCADE;

--
-- Constraints for table `stock_alerts`
--
ALTER TABLE `stock_alerts`
  ADD CONSTRAINT `fk_alerts_medication` FOREIGN KEY (`medication_id`) REFERENCES `medications` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  ADD CONSTRAINT `fk_alerts_pharmacy` FOREIGN KEY (`pharmacy_id`) REFERENCES `pharmacies` (`id`) ON DELETE CASCADE ON UPDATE CASCADE;

--
-- Constraints for table `traffic_logs`
--
ALTER TABLE `traffic_logs`
  ADD CONSTRAINT `fk_traffic_pharmacy` FOREIGN KEY (`pharmacy_id`) REFERENCES `pharmacies` (`id`) ON DELETE SET NULL ON UPDATE CASCADE,
  ADD CONSTRAINT `fk_traffic_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE SET NULL ON UPDATE CASCADE;

--
-- Constraints for table `users`
--
ALTER TABLE `users`
  ADD CONSTRAINT `fk_users_blacklisted_by` FOREIGN KEY (`blacklisted_by`) REFERENCES `users` (`id`) ON DELETE SET NULL ON UPDATE CASCADE;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
