FROM golang:1.27-alpine AS build
RUN apk add --no-cache git
WORKDIR /src
RUN git init && git fetch --depth=1 https://github.com/AlexxIT/go2rtc.git d9f8b7ab499831d312135a34bd5ed6d03cd776dc \
    && git checkout --detach FETCH_HEAD
RUN CGO_ENABLED=0 go build -ldflags "-s -w" -trimpath -o /go2rtc

FROM alexxit/go2rtc:1.11.0
COPY --from=build /go2rtc /usr/local/bin/go2rtc
