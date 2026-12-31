#!/usr/bin/env bb
;; Pure Babashka bridge: derive Löyly verdicts.json from RDM's Allure results
;; and checklist.golden.json so `bb harness/score.clj <CC> --verdicts ...`
;; scores directly from executed Allure evidence (zero duplicated gate logic).
;;
;; Usage:
;;   bb harness/project/rdm/allure-to-verdicts.clj \
;;     --results dhf/allure-results \
;;     --checklist harness/oracle/checklist.golden.json \
;;     --out /tmp/rdm-verdicts.json

(require '[babashka.fs :as fs]
         '[cheshire.core :as json]
         '[clojure.string :as str])

(def ^:private FLAG-KEYS {"--results" :results "--checklist" :checklist "--out" :out})

(defn- parse-args [argv]
  (reduce (fn [opts [flag val]]
            (if-let [k (get FLAG-KEYS flag)] (assoc opts k val) opts))
          {} (partition 2 argv)))

(defn- normalize-item-id [tag]
  (when (string? tag)
    (second (re-matches #"item-(\d+-\d+)" (str/replace tag #"^@" "")))))

(defn- step-statuses [steps]
  (mapcat #(cons (get % "status") (step-statuses (get % "steps"))) (or steps [])))

(defn- effective-status [res]
  (let [all (cons (get res "status") (step-statuses (get res "steps")))]
    (cond
      (some #{"failed" "broken"} all) "failed"
      (= "passed" (get res "status")) "passed"
      :else (or (get res "status") "unknown"))))

(defn- item-ids-of [res]
  (->> (get res "labels")
       (filter #(= "tag" (get % "name")))
       (keep #(normalize-item-id (get % "value")))
       distinct))

(defn- merge-result-file [acc f]
  (let [res (json/parse-string (slurp (str f)))
        entry {:status (effective-status res)
               :test (or (get res "fullName") (get res "name") (fs/file-name f))}]
    (reduce (fn [m id] (update m id (fnil conj []) entry)) acc (item-ids-of res))))

(defn- collect-runs [results-dir]
  (reduce merge-result-file {} (sort (fs/glob results-dir "*-result.json"))))

(defn- verdict-status [runs]
  (let [statuses (map :status runs)]
    (cond
      (some #{"failed" "broken"} statuses) "fail"
      (some #{"passed"} statuses) "pass"
      :else "unreached")))

(defn- item-verdict [runs-by-id {:strs [id]}]
  (let [runs (get runs-by-id id [])
        verdict (verdict-status runs)]
    (if (= verdict "unreached")
      {"id" id "verdict" "fail"
       "evidence" "not reached: no Allure result tagged with this item id"}
      (let [passed (count (filter #(= "passed" (:status %)) runs))
            failed (count (filter #(= "failed" (:status %)) runs))
            sample (str/join ", " (take 3 (map :test runs)))]
        {"id" id "verdict" verdict
         "evidence" (format "Allure: %d passed, %d failed (%s)" passed failed sample)}))))

(defn- run-bridge! [{:keys [results checklist out]}]
  (let [items (get (json/parse-string (slurp checklist)) "items")
        runs-by-id (collect-runs results)
        verdicts (mapv #(item-verdict runs-by-id %) items)
        pass-n (count (filter #(= "pass" (get % "verdict")) verdicts))
        fail-n (- (count verdicts) pass-n)]
    (fs/create-dirs (fs/parent (fs/absolutize out)))
    (spit out (str (json/generate-string verdicts {:pretty true}) "\n"))
    (println (format "allure-to-verdicts: wrote %d verdicts (%d pass, %d fail) -> %s"
                     (count verdicts) pass-n fail-n out))))

(let [opts (parse-args *command-line-args*)]
  (if (and (:results opts) (:checklist opts) (:out opts))
    (run-bridge! opts)
    (do
      (binding [*out* *err*]
        (println "usage: allure-to-verdicts.clj --results DIR --checklist FILE --out FILE"))
      (System/exit 2))))
