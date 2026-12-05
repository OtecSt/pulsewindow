FROM golang:1.26-bookworm AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /server ./cmd/server
FROM alpine:3.23
RUN apk add --no-cache ca-certificates && adduser -D -u 10001 pulse
COPY --from=build /server /usr/local/bin/pulsewindow
USER pulse
EXPOSE 8080 6060
ENTRYPOINT ["pulsewindow"]
