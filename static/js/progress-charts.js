document.addEventListener("DOMContentLoaded", function () {

    /* =========================================
       1. PRESERVE DASHBOARD SCROLL POSITION
    ========================================= */

    // Get the previously saved scroll position.
    const scrollPosition = sessionStorage.getItem(
        "dashboardScrollPosition"
    );

    // Restore scroll position after the page has fully loaded.
    if (scrollPosition !== null) {
        window.addEventListener("load", function () {

            const savedPosition = Number(scrollPosition);

            requestAnimationFrame(function () {
                window.scrollTo(0, savedPosition);

                sessionStorage.removeItem("dashboardScrollPosition");
            });

        });
    }

    // Save scroll position whenever a child dropdown changes.
    document.querySelectorAll(".child-filter-form select").forEach(function (dropdown) {

        dropdown.addEventListener("change", function () {

            sessionStorage.setItem(
                "dashboardScrollPosition",
                window.scrollY
            );

        });

    });


    /* =========================================
       2. READING ACCURACY CHART
    ========================================= */

    const canvas = document.getElementById("accuracyChart");
    const emptyMessage = document.getElementById("accuracyEmpty");
    const dataElement = document.getElementById("accuracy-data");

    if (!canvas || !dataElement) {
        return;
    }

    let records = [];

    try {
        records = JSON.parse(dataElement.textContent);
    } catch (error) {
        console.error("Unable to load reading accuracy data:", error);
    }

    if (!records.length) {
        canvas.hidden = true;

        if (emptyMessage) {
            emptyMessage.hidden = false;
        }

        return;
    }

    const ctx = canvas.getContext("2d");

    if (!ctx) {
        return;
    }

    function drawChart() {
        const ratio = window.devicePixelRatio || 1;
        const width = canvas.clientWidth;
        const height = 280;

        canvas.width = width * ratio;
        canvas.height = height * ratio;

        ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
        ctx.clearRect(0, 0, width, height);

        const padding = {
            top: 25,
            right: 25,
            bottom: 55,
            left: 45
        };

        const chartWidth = width - padding.left - padding.right;
        const chartHeight = height - padding.top - padding.bottom;

        const values = records.slice().reverse();

        const minValue = 0;
        const maxValue = 100;

        // Draw horizontal grid lines and percentage labels.
        ctx.font = "11px Poppins, sans-serif";
        ctx.textAlign = "right";
        ctx.textBaseline = "middle";

        for (let value = 0; value <= 100; value += 20) {
            const y = padding.top +
                chartHeight - (value / 100) * chartHeight;

            ctx.beginPath();
            ctx.strokeStyle = "#e5efdf";
            ctx.lineWidth = 1;
            ctx.moveTo(padding.left, y);
            ctx.lineTo(width - padding.right, y);
            ctx.stroke();

            ctx.fillStyle = "#789078";
            ctx.fillText(value + "%", padding.left - 10, y);
        }

        const points = values.map((record, index) => {
            const accuracy = Math.max(
                minValue,
                Math.min(maxValue, Number(record.accuracy) || 0)
            );

            const x = values.length === 1
                ? padding.left + chartWidth / 2
                : padding.left +
                    (index / (values.length - 1)) * chartWidth;

            const y = padding.top +
                chartHeight - (accuracy / 100) * chartHeight;

            return {
                x,
                y,
                accuracy,
                date: record.completed_at || record.started_at,
                child: record.session__child__name || "Child"
            };
        });

        // Draw the accuracy line.
        if (points.length > 1) {
            ctx.beginPath();
            ctx.strokeStyle = "#65b936";
            ctx.lineWidth = 3;
            ctx.lineJoin = "round";
            ctx.lineCap = "round";

            points.forEach((point, index) => {
                if (index === 0) {
                    ctx.moveTo(point.x, point.y);
                } else {
                    ctx.lineTo(point.x, point.y);
                }
            });

            ctx.stroke();
        }

        // Draw data points.
        points.forEach((point) => {
            ctx.beginPath();
            ctx.arc(point.x, point.y, 5, 0, Math.PI * 2);
            ctx.fillStyle = "#65b936";
            ctx.fill();

            ctx.strokeStyle = "#ffffff";
            ctx.lineWidth = 2;
            ctx.stroke();
        });

        // Draw date labels.
        ctx.fillStyle = "#789078";
        ctx.font = "10px Poppins, sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "top";

        const labelStep = Math.max(
            1,
            Math.ceil(points.length / 6)
        );

        points.forEach((point, index) => {
            if (
                index % labelStep === 0 ||
                index === points.length - 1
            ) {
                const date = point.date
                    ? new Date(point.date).toLocaleDateString(
                        "en-PH",
                        {
                            month: "short",
                            day: "numeric"
                        }
                    )
                    : "Unknown";

                ctx.fillText(
                    date,
                    point.x,
                    height - padding.bottom + 15
                );
            }
        });
    }

    if (emptyMessage) {
        emptyMessage.hidden = true;
    }

    canvas.hidden = false;

    drawChart();

    window.addEventListener("resize", drawChart);

});
