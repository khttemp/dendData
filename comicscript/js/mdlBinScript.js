const mdlBinInfoList = {}
const COUNT_FILE = "COUNT.bin"

async function readFile(path, type="text") {
    // const cacheName = 'script-cache-v2';

    try {
        // const cache = await caches.open(cacheName);
        // let res = await cache.match(path);
        // if (!res) {
            res = await fetch(path);
            if (!res.ok) {
                throw new Error(`${path} パス読込エラー(status: ${res.status})。リフレッシュしてください`);
            }
            // await cache.put(path, res.clone())
        // }
        if (type == "json") {
            return await res.json();
        } else {
            return await res.text();
        }
    } catch (error) {
        throw error;
    }
}

async function processMdlBinList() {
    try {
        const mdlBinListPath = "./mdlBinList.txt";
        const mdlBinListText = await readFile(mdlBinListPath);
        const allMdlBinPathList = mdlBinListText.split('\n')
                            .map(path => path.trim())
                            .filter(path => path !== "");
        for (const path of allMdlBinPathList) {
            let optionPath = path;
            if (path != "-") {
                const jsonContent = await readFile("./mdlBin/" + path, "json");
                const dotIndex = path.lastIndexOf(".");
                optionPath = path.slice(0, dotIndex) + ".bin";
                mdlBinInfoList[optionPath] = jsonContent;
            }
            makeMdlBinOption(optionPath)
        }
    } catch (error) {
        writeError(error.stack);
        throw error;
    }
}

function makeMdlBinOption(basename) {
    const select = document.getElementById("select");
    if (basename == "-") {
        select.innerHTML += safeHtml`
            <option disabled>---</option>
        `;
    } else {
        select.innerHTML += safeHtml`
            <option value="${basename}">${basename}</option>
        `;
    }
}

function makeMdlBinTable(path) {
    const table = document.getElementById("scriptTableData");
    table.innerHTML = "";

    const mdlBinInfo = mdlBinInfoList[path];
    const sortedKeys = Object.keys(mdlBinInfo["data"]).sort((a, b) => {
        const [a1, a2] = a.split('-').map(Number);
        const [b1, b2] = b.split('-').map(Number);
        return a1 - b1 || a2 - b2;
    });

    sortedKeys.forEach(key => {
        const dataSectionRow = table.insertRow();
        const dataSectionData = [
            "-",
            `---#${key}#---`,
            mdlBinInfo["data"][key]["delay"],
            mdlBinInfo["data"][key]["nextSection"]
        ];
        dataSectionData.forEach(text => {
            const cell = dataSectionRow.insertCell();
            cell.textContent = text;
            cell.classList.add("scriptList");
            if (!mdlBinInfo["data"][key]["usedFlag"]) {
                cell.classList.add("not-used-property");
            } else {
                cell.classList.add("section-property");
            }
        });

        mdlBinInfo["data"][key]["scriptList"].forEach((scriptInfo) => {
            const dataRow = table.insertRow();
            scriptInfo.forEach((script, index) => {
                const cell = dataRow.insertCell();
                cell.textContent = script;
                cell.classList.add("scriptList");
                // cmd
                if (index == 1) {
                    cell.classList.add("cmd-name");
                    cell.classList.add("cmd-property");
                }
                // Set3DObj
                if (scriptInfo[1] == "Set3DObj" && index == 2) {
                    if (Number(script) >= 0 && Number(script) < mdlBinInfo["smfList"].length) {
                        cell.classList.add("cmd-param");
                        cell.classList.add("cmd-property");
                        cell.dataset.title = mdlBinInfo["smfList"][Number(script)];
                    }
                }
                // Tx
                else if (scriptInfo[1] == "Tx" && index == 2) {
                    if (Number(script) >= 0 && Number(script) < mdlBinInfo["imgList"].length) {
                        cell.classList.add("cmd-param");
                        cell.classList.add("cmd-property");
                        cell.dataset.title = mdlBinInfo["imgList"][Number(script)];
                    }
                }
                // PlaySE
                else if (scriptInfo[1] == "PlaySE" && index == 2) {
                    if (Number(script) >= 0 && Number(script) < mdlBinInfo["wavList"].length) {
                        cell.classList.add("cmd-param");
                        cell.classList.add("cmd-property");
                        cell.dataset.title = mdlBinInfo["wavList"][Number(script)];
                    }
                }

                if (!mdlBinInfo["data"][key]["usedFlag"]) {
                    cell.classList.add("not-used-property");
                }
            })
        });

        const blankRow = table.insertRow();
        ["------"].forEach(text => {
            const cell = blankRow.insertCell();
            cell.textContent = text;
            cell.classList.add("scriptList");
        })
    });
    makeTooptip();
}

function makeTooptip() {
    const cmdNameItems = document.querySelectorAll(".cmd-name");
    const cmdParamItems = document.querySelectorAll(".cmd-param");
    const tooltip = document.getElementById('custom-tooltip');

    cmdNameItems.forEach(item => {
        item.addEventListener('mouseenter', (event) => {
            const description = CMD[event.target.textContent].description.replaceAll("<br>", "\n");
            tooltip.textContent = description;
            tooltip.classList.add("active");
        });

        item.addEventListener('mousemove', (event) => {
            const offsetX = 20;
            const offsetY = 20;

            tooltip.style.left = `${event.pageX + offsetX}px`;
            tooltip.style.top = `${event.pageY + offsetY}px`;
        });

        item.addEventListener('mouseleave', () => {
            tooltip.textContent = "";
            tooltip.classList.remove("active");
        });
    });

    cmdParamItems.forEach(item => {
        item.addEventListener('mouseenter', (event) => {
            const title = event.target.dataset.title;
            tooltip.textContent = title;
            tooltip.classList.add("active");
        });

        item.addEventListener('mousemove', (event) => {
            const offsetX = 20;
            const offsetY = 20;

            tooltip.style.left = `${event.pageX + offsetX}px`;
            tooltip.style.top = `${event.pageY + offsetY}px`;
        });

        item.addEventListener('mouseleave', () => {
            tooltip.textContent = "";
            tooltip.classList.remove("active");
        });
    });
}

function readAllFile() {
    processMdlBinList();
}

function writeError(error) {
    document.getElementById("errorDiv").textContent += error;
    document.getElementById("errorDiv").textContent += "\n";
}

function init() {
    document.getElementById("errorDiv").textContent = "";

    const select = document.getElementById("select");
    select.addEventListener("change", (event) => makeMdlBinTable(event.target.value));

    readAllFile();
}

init();