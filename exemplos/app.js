function lerNumeros() {
    const texto1 = document.getElementById("numero1").value;
    const texto2 = document.getElementById("numero2").value;

    if (texto1 === "" || texto2 === "") {
        return null;
    }

    return [Number(texto1), Number(texto2)];
}

const mostrarResultado = (valor) => {
    // toFixed evita resultados como 0.30000000000000004
    const arredondado = Number(valor.toFixed(10));
    document.getElementById("resultado").textContent = `Resultado: ${arredondado}`;
};

const mostrarAviso = (mensagem) => {
    document.getElementById("resultado").textContent = mensagem;
};

class Calculadora {
    somar(a, b) {
        return a + b;
    }

    subtrair(a, b) {
        return a - b;
    }
}

const calculadora = new Calculadora();

function calcular(operacao) {
    const numeros = lerNumeros();

    if (!numeros) {
        mostrarAviso("Preencha os dois números.");
        return;
    }

    const [a, b] = numeros;
    mostrarResultado(operacao.call(calculadora, a, b));
}

document.getElementById("btn-somar").addEventListener("click", () => {
    calcular(calculadora.somar);
});

document.getElementById("btn-subtrair").addEventListener("click", () => {
    calcular(calculadora.subtrair);
});
